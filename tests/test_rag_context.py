"""Regression tests for budget-aware RAG context."""

import json
from unittest.mock import Mock

import pytest

from src.rag.context import build_messages
from src.rag.answer import generate_answer
from src.rag.prompts import REFUSAL_MESSAGE
from src.rag.provider import (
    MAX_MESSAGE_BYTES,
    ProviderUnavailableError,
    message_bytes,
)


def make_hit(n, text):
    return {
        "chunk_id": f"TEST_CH{n:04d}",
        "document_id": f"TEST_{n:03d}",
        "title": f"Test document {n}",
        "source_url": f"https://example.com/{n}",
        "service": "email",
        "format": "html",
        "section": "Troubleshooting",
        "page": None,
        "text": text,
        "license_status": "synthetic",
        "source_sha256": "0" * 64,
        "score": 0.03,
        "rank": n,
    }


def payload(messages):
    return json.loads(messages[1]["content"])


def test_five_large_chunks_fit_budget():
    hits = [
        make_hit(n, "A" * 1500)
        for n in range(1, 6)
    ]

    messages, sources = build_messages("Test question", hits)

    assert message_bytes(messages) <= MAX_MESSAGE_BYTES
    assert 0 < len(sources) < len(hits)
    assert sources[0]["chunk_id"] == hits[0]["chunk_id"]


def test_small_chunks_are_preserved():
    hits = [
        make_hit(n, "Useful evidence.")
        for n in range(1, 6)
    ]

    messages, sources = build_messages("Test question", hits)

    assert len(sources) == 5
    assert len(payload(messages)["retrieved_evidence"]) == 5


def test_unicode_and_json_escaping():
    hits = [
        make_hit(n, 'සිංහල "test" \n \\ ' * 150)
        for n in range(1, 6)
    ]

    messages, sources = build_messages("Test question", hits)

    assert message_bytes(messages) <= MAX_MESSAGE_BYTES


def test_skip_oversized_chunk_and_keep_smaller_one():
    hits = [
        make_hit(1, "A" * 10000),
        make_hit(2, "Useful evidence."),
    ]

    messages, sources = build_messages("Test question", hits)

    assert len(sources) == 1
    assert sources[0]["chunk_id"] == hits[1]["chunk_id"]
    assert sources[0]["n"] == 1
    assert payload(messages)["retrieved_evidence"][0]["n"] == 1


def test_citation_alignment():
    hits = [
        make_hit(1, "First evidence."),
        make_hit(2, "A" * 10000),
        make_hit(3, "Third evidence."),
    ]

    messages, sources = build_messages("Test question", hits)
    evidence = payload(messages)["retrieved_evidence"]

    assert [s["n"] for s in sources] == [1, 2]
    assert [e["n"] for e in evidence] == [1, 2]
    assert [s["chunk_id"] for s in sources] == [
        hits[0]["chunk_id"],
        hits[2]["chunk_id"],
    ]
    assert [e["text"] for e in evidence] == [
        hits[0]["text"],
        hits[2]["text"],
    ]


def test_recent_history_is_prioritised():
    history = [
        {"role": "user", "content": "A" * 10000},
        {"role": "assistant", "content": "Recent response."},
        {"role": "user", "content": "Recent question."},
    ]

    messages, sources = build_messages(
        "Follow-up question",
        [make_hit(1, "Useful evidence.")],
        history,
    )

    assert message_bytes(messages) <= MAX_MESSAGE_BYTES
    assert payload(messages)["history"] == history[-2:]
    assert len(sources) == 1


def test_oversized_question_rejected():
    with pytest.raises(
        ProviderUnavailableError,
        match="Question exceeds configured size budget",
    ):
        build_messages("A" * 10000, [])


def test_no_fitting_evidence_refuses_without_api(monkeypatch):
    provider = Mock(
        side_effect=AssertionError("Unexpected API request")
    )

    monkeypatch.setattr(
        "src.rag.answer.request_completion", provider
    )

    result = generate_answer(
        "Test question",
        [make_hit(1, "A" * 10000)],
    )

    assert result["refused"] is True
    assert result["answer"] == REFUSAL_MESSAGE
    assert result["sources"] == []
    assert result["tool_calls"] == []
    provider.assert_not_called()


def test_duplicate_chunk_validation_preserved():
    hit = make_hit(1, "Useful evidence.")

    with pytest.raises(ValueError, match="Duplicate chunk ID"):
        build_messages("Test question", [hit, hit])


def test_empty_chunk_validation_preserved():
    with pytest.raises(ValueError, match="Empty chunk"):
        build_messages("Test question", [make_hit(1, " ")])


def test_invalid_history_role_rejected():
    history = [
        {"role": "system", "content": "Invalid instruction"}
    ]

    with pytest.raises(ValueError, match="Invalid history role"):
        build_messages(
            "Test question",
            [make_hit(1, "Useful evidence.")],
            history,
        )
