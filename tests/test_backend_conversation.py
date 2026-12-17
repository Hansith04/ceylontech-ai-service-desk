"""Verify conversational retrieval integration with the backend."""

from unittest.mock import patch

import pytest

from backend.main import ask
from backend.schemas import AskRequest


PREVIOUS_QUESTION = (
    "How do I configure the outgoing SMTP server in Thunderbird?"
)

HISTORY = [
    {
        "role": "user",
        "content": PREVIOUS_QUESTION,
    },
    {
        "role": "assistant",
        "content": "Open Thunderbird Account Settings.",
    },
]


@pytest.mark.parametrize(
    "question,history,should_enrich",
    [
        ("Where can I edit those settings?", HISTORY, True),
        ("How do I change it?", HISTORY, True),
        ("What is SMTP?", HISTORY, False),
        ("How do I clear a Windows print queue?", HISTORY, False),
        ("Why is it important to update Windows?", HISTORY, False),
        ("Where can I edit those settings?", [], False),
    ],
)
def test_backend_conversational_query(
    question, history, should_enrich
):
    request = AskRequest(
        question=question,
        history=history,
    )

    mock_result = {
        "answer": "Mocked answer.",
        "refused": False,
        "sources": [],
        "tool_calls": [],
    }

    expected_query = (
        f"{PREVIOUS_QUESTION}\nFollow-up question: {question}"
        if should_enrich
        else question
    )

    with (
        patch("backend.main.search", return_value=[]) as search_mock,
        patch(
            "backend.main.generate_answer",
            return_value=mock_result,
        ) as answer_mock,
    ):
        response = ask(request)

    search_mock.assert_called_once_with(expected_query, k=5)

    answer_mock.assert_called_once_with(
        question=expected_query,
        hits=[],
        history=history,
    )

    assert response["answer"] == mock_result["answer"]
    assert response["refused"] is False
    assert response["latency_ms"] >= 0
