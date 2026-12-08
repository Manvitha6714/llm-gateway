
import httpx

from app.core.config import (
    CHAT_ENDPOINT,
    MODELS,
    REQUEST_TIMEOUT
)


def call_ollama(
    model: str,
    prompt: str,
    temperature: float = 0.0
):
    if model not in MODELS:
        raise ValueError(f"Unknown model: {model}")

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False,
        "options": {
            "temperature": temperature
        }
    }

    response = httpx.post(
        CHAT_ENDPOINT,
        json=payload,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    if "message" not in data:
        raise ValueError("Invalid Ollama response")

    if "content" not in data["message"]:
        raise ValueError("Missing model response content")

    return data
