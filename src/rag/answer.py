"""Grounded answer generation for Checkpoint 1."""

import json
import re

from src.contracts import (
    AnswerResult,
    HistoryMessage,
    RetrievalHit,
)
from src.rag.context import build_messages
from src.rag.prompts import REFUSAL_MESSAGE
from src.rag.provider import (
    ProviderUnavailableError,
    request_completion,
)


def _refusal() -> AnswerResult:
    return {
        "answer": REFUSAL_MESSAGE,
        "refused": True,
        "sources": [],
        "tool_calls": [],
    }


def generate_answer(
    question: str,
    hits: list[RetrievalHit],
    history: list[HistoryMessage] | None = None,
) -> AnswerResult:

    messages, sources = build_messages(
        question, hits, history
    )

    if not sources:
        return _refusal()

    raw = request_completion(messages)

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        raise ProviderUnavailableError(
            "Invalid JSON response from LLM"
        ) from None

    if (
        not isinstance(result, dict)
        or set(result) != {"answer", "refused"}
        or not isinstance(result["answer"], str)
        or type(result["refused"]) is not bool
    ):
        raise ProviderUnavailableError(
            "Invalid structured response from LLM"
        )

    if result["refused"]:
        return _refusal()

    answer = result["answer"].strip()

    if not answer or answer == REFUSAL_MESSAGE:
        raise ProviderUnavailableError(
            "Invalid non-refusal answer"
        )

    citations = set(re.findall(r"\[([0-9]+)\]", answer))

    available = {
        str(source["n"]): source
        for source in sources
    }

    if not citations:
        raise ProviderUnavailableError(
            "Answer contains no citations"
        )

    if not citations.issubset(available):
        raise ProviderUnavailableError(
            "Answer contains invalid citations"
        )

    cited_sources = [
        source for source in sources
        if str(source["n"]) in citations
    ]

    return {
        "answer": answer,
        "refused": False,
        "sources": cited_sources,
        "tool_calls": [],
    }
