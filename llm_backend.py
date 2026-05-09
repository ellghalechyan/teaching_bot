import os
import httpx
from dotenv import load_dotenv

load_dotenv()

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:8080")


def generate(
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> str:
    url = f"{LLM_BASE_URL}/v1/chat/completions"

    payload = {
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        response = httpx.post(url, json=payload, timeout=120.0)
        response.raise_for_status()
    except httpx.ConnectError:
        raise RuntimeError(
            "Cannot reach the LLM server. "
            "Make sure llama.cpp is running: llama-server -m model.gguf --port 8080"
        )
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"LLM server error: {e.response.status_code}")

    data = response.json()
    return data["choices"][0]["message"]["content"].strip()


def health_check() -> bool:
    try:
        httpx.get(f"{LLM_BASE_URL}/health", timeout=5.0)
        return True
    except Exception:
        return False