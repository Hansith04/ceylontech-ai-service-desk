"""Construct budget-aware grounded LLM messages."""

import json

from src.contracts import (
    HistoryMessage,
    RetrievalHit,
    SourceReference,
)
from src.rag.prompts import SYSTEM_PROMPT
from src.rag.provider import (
    MAX_MESSAGE_BYTES,
    ProviderUnavailableError,
    message_bytes,
)


def build_messages(
    question: str,
    hits: list[RetrievalHit],
    history: list[HistoryMessage] | None = None,
) -> tuple[list[dict[str, str]], list[SourceReference]]:

    if not question.strip():
        raise ValueError("Question must not be empty")

    evidence = []
    sources: list[SourceReference] = []
    seen_ids = set()
    safe_history = []

    # Validate all retrieved chunks.
    for hit in hits:
        chunk_id = hit["chunk_id"]

        if chunk_id in seen_ids:
            raise ValueError(f"Duplicate chunk ID: {chunk_id}")

        if not hit["text"].strip():
            raise ValueError(f"Empty chunk: {chunk_id}")

        seen_ids.add(chunk_id)

    # Validate conversation history.
    for message in history or []:
        if message["role"] not in ("user", "assistant"):
            raise ValueError("Invalid history role")

    def make_messages():
        payload = {
            "question": question.strip(),
            "history": safe_history,
            "retrieved_evidence": evidence,
        }

        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": json.dumps(
                    payload,
                    ensure_ascii=False,
                ),
            },
        ]

    # Ensure the question and system prompt fit.
    if message_bytes(make_messages()) > MAX_MESSAGE_BYTES:
        raise ProviderUnavailableError(
            "Question exceeds configured size budget"
        )

    # Prioritise complete evidence in retrieval order.
    for hit in hits:
        n = len(evidence) + 1

        evidence.append({
            "n": n,
            "title": hit["title"],
            "section": hit["section"],
            "page": hit["page"],
            "text": hit["text"],
        })

        if message_bytes(make_messages()) > MAX_MESSAGE_BYTES:
            evidence.pop()
            continue

        sources.append({
            "n": n,
            "chunk_id": hit["chunk_id"],
            "document_id": hit["document_id"],
            "title": hit["title"],
            "source_url": hit["source_url"],
            "section": hit["section"],
            "page": hit["page"],
        })

    # Add the most recent conversation history
    # using the remaining message budget.
    for message in reversed(history or []):
        safe_history.insert(0, {
            "role": message["role"],
            "content": message["content"],
        })

        if message_bytes(make_messages()) > MAX_MESSAGE_BYTES:
            safe_history.pop(0)
            break

    return make_messages(), sources
