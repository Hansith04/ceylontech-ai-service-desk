"""Automated tests for grounded answer generation."""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.rag.answer import generate_answer
from src.rag.prompts import REFUSAL_MESSAGE
from src.rag.provider import ProviderUnavailableError


@pytest.fixture
def hits():
    root = Path(__file__).resolve().parents[1]
    path = root / "data/sample/chunks_sample.jsonl"

    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]

    return [
        {**row, "score": 0.03, "rank": i}
        for i, row in enumerate(rows[:2], start=1)
    ]


@pytest.fixture(autouse=True)
def provider(monkeypatch):
    mock = Mock(
        side_effect=AssertionError(
            "Unexpected provider request"
        )
    )

    monkeypatch.setattr(
        "src.rag.answer.request_completion", mock
    )

    return mock


def test_valid_multiple_citations(hits, provider):
    provider.side_effect = None
    provider.return_value = json.dumps({
        "answer": "Evidence [2] and [1]. Again [2].",
        "refused": False,
    })

    result = generate_answer("Test question", hits)

    assert result["refused"] is False
    assert [s["n"] for s in result["sources"]] == [1, 2]
    assert result["tool_calls"] == []
    provider.assert_called_once()


def test_empty_retrieval(provider):
    result = generate_answer("Unknown question", [])

    assert result == {
        "answer": REFUSAL_MESSAGE,
        "refused": True,
        "sources": [],
        "tool_calls": [],
    }

    provider.assert_not_called()


def test_model_refusal(hits, provider):
    provider.side_effect = None
    provider.return_value = json.dumps({
        "answer": REFUSAL_MESSAGE,
        "refused": True,
    })

    result = generate_answer("Unknown question", hits)

    assert result["refused"] is True
    assert result["answer"] == REFUSAL_MESSAGE
    assert result["sources"] == []


@pytest.mark.parametrize("raw", [
    "invalid JSON",
    "[]",
    '{"answer":"Test [1]"}',
    '{"answer":"Test [1]","refused":false,"extra":1}',
    '{"answer":"Test [1]","refused":"false"}',
    '{"answer":123,"refused":false}',
    '{"answer":"","refused":false}',
    json.dumps({
        "answer": REFUSAL_MESSAGE,
        "refused": False,
    }),
    '{"answer":"Invalid [99]","refused":false}',
    '{"answer":"Mixed [1] [99]","refused":false}',
    '{"answer":"Invalid [0]","refused":false}',
    '{"answer":"Invalid [01]","refused":false}',
])
def test_invalid_responses(raw, hits, provider):
    provider.side_effect = None
    provider.return_value = raw

    with pytest.raises(ProviderUnavailableError):
        generate_answer("Test question", hits)


def test_provider_failure_is_not_refusal(hits, provider):
    provider.side_effect = ProviderUnavailableError(
        "Provider unavailable"
    )

    with pytest.raises(ProviderUnavailableError):
        generate_answer("Test question", hits)


def test_citationless_answer_returns_refusal(hits, provider):
    provider.side_effect = None
    provider.return_value = json.dumps({
        "answer": "No citations",
        "refused": False,
    })

    result = generate_answer("Test question", hits)

    assert result == {
        "answer": REFUSAL_MESSAGE,
        "refused": True,
        "sources": [],
        "tool_calls": [],
    }

    provider.assert_called_once()
