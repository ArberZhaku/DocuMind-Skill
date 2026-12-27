"""Local Ollama HTTP integration."""

from __future__ import annotations

from typing import Any

import httpx

from .errors import OllamaError


class OllamaClient:
    """Small HTTP client for Ollama embeddings, chat, and model checks."""

    def __init__(
        self,
        url: str,
        timeout_seconds: float = 120,
    ) -> None:
        self.url = url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def _post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = httpx.post(
                f"{self.url}{endpoint}",
                json=payload,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            data = response.json()
        except httpx.ConnectError as error:
            raise OllamaError(
                f"Could not connect to Ollama at {self.url}. "
                "Make sure Ollama is running."
            ) from error
        except httpx.HTTPStatusError as error:
            detail = error.response.text.strip()
            raise OllamaError(
                f"Ollama returned HTTP {error.response.status_code}: {detail}"
            ) from error
        except (httpx.RequestError, ValueError) as error:
            raise OllamaError(f"Ollama request failed: {error}") from error

        if not isinstance(data, dict):
            raise OllamaError("Ollama returned an invalid JSON response.")
        return data

    def embed(self, text: str, model: str) -> list[float]:
        """Generate one embedding vector."""

        data = self._post("/api/embed", {"model": model, "input": text})
        embeddings = data.get("embeddings", [])
        if not embeddings:
            raise OllamaError("Ollama returned no embedding.")
        vector = embeddings[0]
        if not isinstance(vector, list):
            raise OllamaError("Ollama returned an invalid embedding.")
        return [float(value) for value in vector]

    def chat(self, prompt: str, model: str, temperature: float = 0) -> str:
        """Generate a chat response."""

        data = self._post(
            "/api/chat",
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": temperature},
            },
        )
        message = data.get("message", {})
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise OllamaError("Ollama returned no chat response.")
        return content.strip()

    def available_models(self) -> set[str]:
        """Return model names reported by Ollama."""

        try:
            response = httpx.get(
                f"{self.url}/api/tags",
                timeout=min(self.timeout_seconds, 30),
            )
            response.raise_for_status()
            data = response.json()
        except httpx.ConnectError as error:
            raise OllamaError(
                f"Could not connect to Ollama at {self.url}. "
                "Make sure Ollama is running."
            ) from error
        except httpx.HTTPStatusError as error:
            raise OllamaError(
                f"Ollama returned HTTP {error.response.status_code} "
                "while listing models."
            ) from error
        except (httpx.RequestError, ValueError) as error:
            raise OllamaError(f"Ollama model check failed: {error}") from error

        models = data.get("models", []) if isinstance(data, dict) else []
        names = set()
        for model in models:
            name = model.get("name") if isinstance(model, dict) else None
            if isinstance(name, str):
                names.add(name)
        return names

    def missing_models(self, required: list[str]) -> list[str]:
        """Return required model names that are not available."""

        available = self.available_models()
        missing = []
        for name in required:
            if name not in available and not any(
                model.startswith(f"{name}:") for model in available
            ):
                missing.append(name)
        return missing
