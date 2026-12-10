import asyncio
import json
from unittest.mock import patch

import httpx
import pytest

from app.services.ollama_client import (
    OllamaClientError,
    generate_response,
)


REAL_ASYNC_CLIENT = httpx.AsyncClient


def run_with_mock_ollama(handler):
    """Run the Ollama client using an in-memory HTTP transport."""

    def create_client(**kwargs):
        transport = httpx.MockTransport(handler)

        return REAL_ASYNC_CLIENT(
            transport=transport,
            **kwargs
        )

    return patch(
        "app.services.ollama_client.httpx.AsyncClient",
        side_effect=create_client
    )


def test_generate_response_returns_model_content(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://ollama.test")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen3.5:4b")

    def handler(request):
        payload = json.loads(request.content)

        assert request.url.path == "/api/chat"
        assert payload["model"] == "qwen3.5:4b"
        assert payload["stream"] is False
        assert payload["think"] is False
        assert payload["messages"][0]["content"] == "Explain an error"

        return httpx.Response(
            200,
            json={
                "message": {
                    "content": "This is a test diagnosis."
                }
            },
            request=request
        )

    with run_with_mock_ollama(handler):
        result = asyncio.run(
            generate_response([
                {
                    "role": "user",
                    "content": "Explain an error"
                }
            ])
        )

    assert result == "This is a test diagnosis."


def test_generate_response_handles_http_errors():
    def handler(request):
        return httpx.Response(
            500,
            json={"error": "Internal server error"},
            request=request
        )

    with run_with_mock_ollama(handler):
        with pytest.raises(OllamaClientError, match="Unable to communicate"):
            asyncio.run(generate_response([]))


def test_generate_response_handles_invalid_json():
    def handler(request):
        return httpx.Response(
            200,
            content=b"not valid json",
            request=request
        )

    with run_with_mock_ollama(handler):
        with pytest.raises(OllamaClientError, match="invalid response"):
            asyncio.run(generate_response([]))


def test_generate_response_handles_missing_message():
    def handler(request):
        return httpx.Response(
            200,
            json={"response": "Unexpected response format"},
            request=request
        )

    with run_with_mock_ollama(handler):
        with pytest.raises(OllamaClientError, match="invalid response"):
            asyncio.run(generate_response([]))


def test_generate_response_rejects_empty_content():
    def handler(request):
        return httpx.Response(
            200,
            json={"message": {"content": "   "}},
            request=request
        )

    with run_with_mock_ollama(handler):
        with pytest.raises(OllamaClientError, match="empty response"):
            asyncio.run(generate_response([]))
