import os

import httpx


class OllamaClientError(Exception):
    """Raised when communication with Ollama fails."""


async def generate_response(messages: list[dict]) -> str:
    """Send a chat request to Ollama and return the model response."""

    base_url = os.getenv(
        "OLLAMA_BASE_URL",
        "http://host.docker.internal:11434"
    ).rstrip("/")

    model = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    timeout = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "90"))

    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "think": False,
        "keep_alive": "5m"
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{base_url}/api/chat",
                json=payload
            )

            response.raise_for_status()

    except (httpx.HTTPError, ValueError) as exc:
        raise OllamaClientError(
            f"Unable to communicate with Ollama: {exc}"
        ) from exc

    try:
        result = response.json()
        content = result["message"]["content"]

    except (ValueError, KeyError, TypeError) as exc:
        raise OllamaClientError(
            "Ollama returned an invalid response"
        ) from exc

    if not isinstance(content, str) or not content.strip():
        raise OllamaClientError(
            "Ollama returned an empty response"
        )

    return content.strip()
