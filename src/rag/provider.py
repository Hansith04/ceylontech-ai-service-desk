"""Groq provider adapter for grounded answer generation."""

import json
import os
from pathlib import Path

from dotenv import dotenv_values
from groq import Groq, APIError


class ProviderUnavailableError(RuntimeError):
    """The configured LLM could not return a usable response."""


MAX_MESSAGE_BYTES = 6000
MAX_COMPLETION_TOKENS = 768


def message_bytes(messages: list[dict[str, str]]) -> int:
    """Conservative serialized input-size measurement."""
    return len(
        json.dumps(
            messages, ensure_ascii=False
        ).encode("utf-8")
    )


RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "grounded_answer",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "answer": {"type": "string"},
                "refused": {"type": "boolean"},
            },
            "required": ["answer", "refused"],
            "additionalProperties": False,
        },
    },
}


def request_completion(messages: list[dict[str, str]]) -> str:
    if message_bytes(messages) > MAX_MESSAGE_BYTES:
        raise ProviderUnavailableError(
            "LLM input exceeds configured size budget"
        )

    env_path = Path(__file__).resolve().parents[2] / ".env"
    config = dotenv_values(env_path)

    key = os.getenv("GROQ_API_KEY") or config.get("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL") or config.get("GROQ_MODEL")

    if not key:
        raise ProviderUnavailableError("Groq API key is missing")

    if model != "openai/gpt-oss-120b":
        raise ProviderUnavailableError(
            "Groq model is missing or not approved"
        )

    try:
        with Groq(
            api_key=key,
            base_url="https://api.groq.com",
            timeout=30.0,
            max_retries=0,
        ) as client:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                reasoning_effort="low",
                temperature=0,
                max_completion_tokens=MAX_COMPLETION_TOKENS,
                response_format=RESPONSE_FORMAT,
            )
    except APIError as exc:
        raise ProviderUnavailableError(
            f"Groq request failed: {type(exc).__name__}"
        ) from None

    if not response.choices:
        raise ProviderUnavailableError("Groq returned no choices")

    choice = response.choices[0]

    if choice.finish_reason != "stop":
        raise ProviderUnavailableError(
            "Groq response did not complete normally"
        )

    content = choice.message.content

    if not content or not content.strip():
        raise ProviderUnavailableError("Groq returned empty content")

    return content
