"""Prepare retrieval queries for conversational follow-ups."""

import re

from src.contracts import HistoryMessage


_REFERENCE_PATTERN = re.compile(
    r"\b(?:it|its|them|this|that|these|those)\b",
    re.IGNORECASE,
)

_FOLLOW_UP_PATTERN = re.compile(
    r"^(?:and\b|what about\b|how about\b|"
    r"why\??$|where\??$|how\??$|"
    r"what next\??$|what else\??$)",
    re.IGNORECASE,
)

_TOPIC_PATTERN = re.compile(
    r"\b(?:"
    r"thunderbird|outlook|smtp|imap|pop3|e-?mail|"
    r"firefox|chrome|chromium|edge|browser|"
    r"windows|linux|ubuntu|macos|freebsd|"
    r"printer|printing|print\s+queue|cups|"
    r"wireguard|openvpn|vpn|"
    r"dns|dhcp|wi-?fi|network|router|"
    r"libreoffice|writer|calc|impress|"
    r"excel|powerpoint|microsoft\s+word"
    r")\b",
    re.IGNORECASE,
)

_MAX_CONTEXT_CHARS = 500
_MAX_FOLLOW_UP_WORDS = 15


def _is_contextual_follow_up(question: str) -> bool:
    """Detect short questions without an explicit technical topic."""

    if not question.strip():
        return False

    if len(question.split()) > _MAX_FOLLOW_UP_WORDS:
        return False

    if _TOPIC_PATTERN.search(question):
        return False

    return bool(
        _REFERENCE_PATTERN.search(question)
        or _FOLLOW_UP_PATTERN.search(question)
    )


def prepare_retrieval_query(
    question: str,
    history: list[HistoryMessage] | None = None,
) -> str:
    """Enrich contextual questions using the latest topic anchor."""

    question = question.strip()

    if not question or not history:
        return question

    if not _is_contextual_follow_up(question):
        return question

    for message in reversed(history):
        if message["role"] != "user":
            continue

        previous = message["content"].strip()

        if not previous or previous == question:
            continue

        if _is_contextual_follow_up(previous):
            continue

        return (
            f"{previous[:_MAX_CONTEXT_CHARS]}\n"
            f"Follow-up question: {question}"
        )

    return question
