"""Low-level Ollama HTTP client."""

from dataclasses import dataclass
from typing import Any, cast

import httpx

from ai_services.ollama.errors import (
    OllamaResponseError,
    OllamaTimeoutError,
    OllamaUnavailableError,
)
from ai_services.ollama.models import OllamaChatMessage
from backend.app.core.config import get_settings


@dataclass
class OllamaClient:
    base_url: str | None = None
    timeout_seconds: float | None = None

    def _url(self, path: str) -> str:
        settings = get_settings()
        base_url = (self.base_url or settings.ollama_base_url).rstrip("/")
        return f"{base_url}{path}"

    def list_models(self) -> list[str]:
        try:
            response = httpx.get(
                self._url("/api/tags"),
                timeout=self.timeout_seconds or get_settings().ollama_timeout_seconds,
            )
            response.raise_for_status()
            payload = cast(dict[str, Any], response.json())
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError("Ollama model detection timed out") from exc
        except httpx.RequestError as exc:
            raise OllamaUnavailableError(
                "Ollama is unavailable during model detection"
            ) from exc
        except (httpx.HTTPStatusError, ValueError, TypeError) as exc:
            raise OllamaResponseError(
                "Ollama returned an invalid model list"
            ) from exc

        model_entries = payload.get("models")
        if not isinstance(model_entries, list):
            raise OllamaResponseError("Ollama model list has no models array")

        names: list[str] = []
        for entry in model_entries:
            if isinstance(entry, dict):
                name = entry.get("name")
                if isinstance(name, str) and name:
                    names.append(name)
        return names

    def chat(
        self,
        model: str,
        messages: list[OllamaChatMessage],
    ) -> dict[str, Any]:
        try:
            response = httpx.post(
                self._url("/api/chat"),
                json={
                    "model": model,
                    "messages": [message.model_dump() for message in messages],
                    "stream": False,
                    "options": {
                        "num_predict": 700,
                        "temperature": 0.2,
                        "top_p": 0.9,
                    },
                },
                timeout=self.timeout_seconds or get_settings().ollama_timeout_seconds,
            )
            response.raise_for_status()
            payload = cast(dict[str, Any], response.json())
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError("Ollama inference timed out") from exc
        except httpx.RequestError as exc:
            raise OllamaUnavailableError(
                "Ollama is unavailable during inference"
            ) from exc
        except (httpx.HTTPStatusError, ValueError, TypeError) as exc:
            raise OllamaResponseError(
                "Ollama returned an invalid inference response"
            ) from exc

        message = payload.get("message")
        if not isinstance(message, dict) or not isinstance(
            message.get("content"),
            str,
        ):
            raise OllamaResponseError("Ollama chat response has no message content")
        return payload

