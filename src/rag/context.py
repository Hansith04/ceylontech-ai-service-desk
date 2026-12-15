"""Construct grounded LLM messages and source references."""

import json

from src.contracts import (
    HistoryMessage,
    RetrievalHit,
    SourceReference,
)
from src.rag.prompts import SYSTEM_PROMPT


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

    for n, hit in enumerate(hits, start=1):
        chunk_id = hit["chunk_id"]

        if chunk_id in seen_ids:
            raise ValueError(f"Duplicate chunk ID: {chunk_id}")

        if not hit["text"].strip():
            raise ValueError(f"Empty chunk: {chunk_id}")

        seen_ids.add(chunk_id)

        evidence.append({
            "n": n,
            "title": hit["title"],
            "section": hit["section"],
            "page": hit["page"],
            "text": hit["text"],
        })

        sources.append({
            "n": n,
            "chunk_id": chunk_id,
            "document_id": hit["document_id"],
            "title": hit["title"],
            "source_url": hit["source_url"],
            "section": hit["section"],
            "page": hit["page"],
        })

    safe_history = []

    for message in history or []:
        if message["role"] not in ("user", "assistant"):
            raise ValueError("Invalid history role")

        safe_history.append({
            "role": message["role"],
            "content": message["content"],
        })

    payload = {
        "question": question.strip(),
        "history": safe_history,
        "retrieved_evidence": evidence,
    }

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": json.dumps(
                payload,
                ensure_ascii=False,
            ),
        },
    ]

    return messages, sources
