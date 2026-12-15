"""Automated tests for LLM input-budget protection."""

from unittest.mock import patch
from types import SimpleNamespace

import pytest

from src.rag.provider import (
    MAX_MESSAGE_BYTES,
    MAX_COMPLETION_TOKENS,
    ProviderUnavailableError,
    message_bytes,
    request_completion,
)


def test_normal_message_budget():
    messages = [
        {"role": "user", "content": "VPN troubleshooting"}
    ]

    assert message_bytes(messages) < MAX_MESSAGE_BYTES


def test_unicode_measurement():
    ascii_messages = [
        {"role": "user", "content": "abcde"}
    ]
    unicode_messages = [
        {"role": "user", "content": "සිංහල"}
    ]

    assert message_bytes(unicode_messages) > message_bytes(
        ascii_messages
    )


def test_oversized_input_rejected():
    messages = [
        {"role": "user", "content": "A" * 10000}
    ]

    with patch("src.rag.provider.Groq") as mock:
        with pytest.raises(
            ProviderUnavailableError, match="size budget"
        ):
            request_completion(messages)

        mock.assert_not_called()


def test_exact_budget_boundary(monkeypatch):
    messages = [{"role": "user", "content": ""}]

    remaining = MAX_MESSAGE_BYTES - message_bytes(messages)
    messages[0]["content"] = "A" * remaining

    assert message_bytes(messages) == MAX_MESSAGE_BYTES

    monkeypatch.setenv("GROQ_API_KEY", "synthetic-test-key")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")

    with patch("src.rag.provider.Groq") as mock:
        client = mock.return_value.__enter__.return_value

        client.chat.completions.create.return_value = (
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(content="{}"),
                    )
                ]
            )
        )

        assert request_completion(messages) == "{}"
        client.chat.completions.create.assert_called_once()

        mock.reset_mock()
        messages[0]["content"] += "A"

        with pytest.raises(ProviderUnavailableError):
            request_completion(messages)

        mock.assert_not_called()


def test_completion_budget():
    assert MAX_COMPLETION_TOKENS == 768


def test_real_sdk_endpoint(monkeypatch):
    """Verify the actual SDK request URL without network access."""
    import httpx
    import json
    from groq import Groq as RealGroq

    requests = []

    def handler(request):
        requests.append(request)

        return httpx.Response(
            200,
            json={
                "id": "synthetic-test",
                "object": "chat.completion",
                "created": 1,
                "model": "openai/gpt-oss-120b",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "content": (
                                '{"answer":"Test [1]",'
                                '"refused":false}'
                            ),
                        },
                    }
                ],
            },
        )

    monkeypatch.setenv(
        "GROQ_API_KEY", "synthetic-test-key"
    )
    monkeypatch.setenv(
        "GROQ_MODEL", "openai/gpt-oss-120b"
    )

    monkeypatch.setattr(
        "src.rag.provider.dotenv_values",
        lambda *args, **kwargs: {},
    )

    def offline_client(**kwargs):
        return RealGroq(
            **kwargs,
            http_client=httpx.Client(
                transport=httpx.MockTransport(handler)
            ),
        )

    monkeypatch.setattr(
        "src.rag.provider.Groq", offline_client
    )

    raw = request_completion([
        {"role": "user", "content": "Synthetic test"}
    ])

    assert len(requests) == 1

    assert str(requests[0].url) == (
        "https://api.groq.com/openai/v1/chat/completions"
    )

    body = json.loads(requests[0].content)

    assert body["model"] == "openai/gpt-oss-120b"
    assert body["response_format"]["json_schema"]["strict"]
    assert body["max_completion_tokens"] == 768

    assert json.loads(raw)["answer"] == "Test [1]"
