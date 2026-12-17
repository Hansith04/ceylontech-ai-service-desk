"""Regression tests for conversational retrieval queries."""

import pytest

from src.rag.conversation import prepare_retrieval_query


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
        "content": "Open Account Settings and select Outgoing Server.",
    },
]


@pytest.mark.parametrize("question", [
    "Where can I edit those settings?",
    "How do I change it?",
    "What about authentication?",
    "Why?",
    "What next?",
    "And the port number?",
])
def test_contextual_follow_up(question):
    result = prepare_retrieval_query(question, HISTORY)

    assert PREVIOUS_QUESTION in result
    assert result.endswith(question)


@pytest.mark.parametrize("question", [
    "How do I clear a Windows print queue?",
    "What is SMTP?",
    "How do I configure WireGuard?",
    "Why does Firefox keep crashing?",
    "How do I create a chart in LibreOffice Calc?",
])
def test_standalone_question_unchanged(question):
    assert prepare_retrieval_query(question, HISTORY) == question


def test_no_history():
    question = "Where can I edit those settings?"
    assert prepare_retrieval_query(question, []) == question


def test_empty_question():
    assert prepare_retrieval_query("   ", HISTORY) == ""


def test_assistant_only_history():
    question = "How do I change it?"
    history = [{"role": "assistant", "content": "SMTP settings"}]

    assert prepare_retrieval_query(question, history) == question


def test_latest_user_question():
    history = HISTORY + [
        {
            "role": "user",
            "content": "How do I clear a Windows print queue?",
        },
        {
            "role": "assistant",
            "content": "Open the printer queue.",
        },
    ]

    result = prepare_retrieval_query("Where can I find it?", history)

    assert "Windows print queue" in result
    assert PREVIOUS_QUESTION not in result


def test_context_length_limit():
    history = [{"role": "user", "content": "A" * 1000}]

    result = prepare_retrieval_query("How do I change it?", history)

    assert result.splitlines()[0] == "A" * 500


def test_long_question_unchanged():
    question = (
        "How can I configure this application to use a different "
        "outgoing mail server when connecting from another network?"
    )

    assert prepare_retrieval_query(question, HISTORY) == question


@pytest.mark.parametrize("question", [
    "Why is it important to update Windows?",
    "What does it mean when Firefox crashes?",
    "How do I fix this printer error?",
    "What about configuring WireGuard?",
])
def test_explicit_topic_change_with_reference(question):
    assert prepare_retrieval_query(question, HISTORY) == question


def test_consecutive_follow_ups_retain_original_topic():
    history = HISTORY + [
        {
            "role": "user",
            "content": "Where can I edit those settings?",
        },
        {
            "role": "assistant",
            "content": "In Thunderbird Account Settings.",
        },
    ]

    question = "What about authentication?"
    result = prepare_retrieval_query(question, history)

    assert PREVIOUS_QUESTION in result
    assert result.endswith(question)
