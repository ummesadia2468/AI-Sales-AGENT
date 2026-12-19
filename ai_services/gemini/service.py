"""Gemini REST inference provider for the sales conversation engine."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

import httpx

from ai_services.ollama.models import (
    OllamaChatMessage,
    OllamaInferenceResult,
    OllamaUsageMetrics,
)
from backend.app.core.config import Settings, get_settings


class GeminiInferenceError(RuntimeError):
    pass


@dataclass
class GeminiInferenceService:
    settings: Settings | None = None

    def _settings(self) -> Settings:
        return self.settings or get_settings()

    def generate(
        self,
        messages: list[OllamaChatMessage],
    ) -> OllamaInferenceResult:
        settings = self._settings()
        if not settings.gemini_api_key:
            raise GeminiInferenceError("GEMINI_API_KEY is required")

        system_parts = [
            message.content
            for message in messages
            if message.role == "system"
        ]
        conversation = [
            {
                "role": "user" if message.role == "user" else "model",
                "parts": [{"text": message.content}],
            }
            for message in messages
            if message.role in ("user", "assistant")
        ]
        payload: dict[str, object] = {
            "contents": conversation,
        }
        if system_parts:
            payload["systemInstruction"] = {
                "parts": [
                    {"text": "\n\n".join(system_parts)}
                ]
            }
        payload["generationConfig"] = {
            "temperature": 0.2,
            "topP": 0.9,
            "maxOutputTokens": 700,
        }

        model = settings.gemini_model.strip() or "gemini-3-flash-preview"
        url = (
            settings.gemini_base_url.rstrip("/")
            + "/v1beta/models/"
            + model
            + ":generateContent"
        )
        started = perf_counter()
        try:
            response = httpx.post(
                url,
                params={"key": settings.gemini_api_key},
                json=payload,
                timeout=settings.gemini_timeout_seconds,
            )
            response.raise_for_status()
            body = response.json()
        except httpx.TimeoutException as exc:
            raise GeminiInferenceError("Gemini request timed out") from exc
        except httpx.RequestError as exc:
            raise GeminiInferenceError("Gemini is unavailable") from exc
        except httpx.HTTPStatusError as exc:
            raise GeminiInferenceError(
                f"Gemini returned HTTP {exc.response.status_code}"
            ) from exc
        except ValueError as exc:
            raise GeminiInferenceError("Gemini returned invalid JSON") from exc

        candidates = body.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            raise GeminiInferenceError("Gemini returned no candidates")
        candidate = candidates[0]
        if not isinstance(candidate, dict):
            raise GeminiInferenceError("Gemini returned an invalid candidate")
        content = candidate.get("content")
        if not isinstance(content, dict):
            raise GeminiInferenceError("Gemini returned no content")
        parts = content.get("parts")
        if not isinstance(parts, list):
            raise GeminiInferenceError("Gemini returned no response parts")
        reply = "".join(
            str(part.get("text", ""))
            for part in parts
            if isinstance(part, dict)
        ).strip()
        if not reply:
            raise GeminiInferenceError("Gemini returned an empty response")

        usage = body.get("usageMetadata")
        prompt_tokens = None
        output_tokens = None
        if isinstance(usage, dict):
            prompt_tokens = usage.get("promptTokenCount")
            output_tokens = usage.get("candidatesTokenCount")
        return OllamaInferenceResult(
            reply=reply,
            model=model,
            metrics=OllamaUsageMetrics(
                prompt_eval_count=(
                    prompt_tokens
                    if isinstance(prompt_tokens, int)
                    else None
                ),
                eval_count=(
                    output_tokens
                    if isinstance(output_tokens, int)
                    else None
                ),
                total_duration_ns=None,
                response_time_ms=round(
                    (perf_counter() - started) * 1000,
                    3,
                ),
            ),
        )
