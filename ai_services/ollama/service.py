"""Reusable Ollama inference service with detection, retries, and metrics."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

from ai_services.ollama.client import OllamaClient
from ai_services.ollama.errors import (
    OllamaError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaTimeoutError,
    OllamaUnavailableError,
)
from ai_services.ollama.models import (
    OllamaChatMessage,
    OllamaInferenceResult,
    OllamaUsageMetrics,
)
from backend.app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class OllamaInferenceService:
    client: OllamaClient | None = None
    settings: Settings | None = None
    selected_model: str | None = None

    def _settings(self) -> Settings:
        return self.settings or get_settings()

    def detect_models(self) -> list[str]:
        client = self.client or OllamaClient()
        names = client.list_models()
        logger.info(
            "Detected local Ollama models",
            extra={"model_count": len(names)},
        )
        return names

    def resolve_model(self) -> str:
        if self.selected_model:
            return self.selected_model

        settings = self._settings()
        models = self.detect_models()
        configured = settings.ollama_model.strip()

        if configured and configured.lower() != "auto":
            if configured not in models:
                raise OllamaModelNotFoundError(
                    f"Configured Ollama model is not installed: {configured}"
                )
            self.selected_model = configured
        else:
            qwen_models = [
                name
                for name in models
                if "qwen" in name.lower()
                and "coder" not in name.lower()
            ]
            candidates = qwen_models or models
            if not candidates:
                raise OllamaModelNotFoundError(
                    "No local Ollama models are installed"
                )
            self.selected_model = candidates[0]

        logger.info(
            "Selected local Ollama model",
            extra={"model": self.selected_model},
        )
        return self.selected_model

    def generate(
        self,
        messages: list[OllamaChatMessage],
    ) -> OllamaInferenceResult:
        settings = self._settings()
        model = self.resolve_model()
        client = self.client or OllamaClient()
        attempt = 0
        started = time.perf_counter()

        while True:
            try:
                payload = client.chat(model=model, messages=messages)
                response_time_ms = (time.perf_counter() - started) * 1000
                reply = str(payload["message"]["content"]).strip()
                if not reply:
                    raise OllamaResponseError(
                        "Ollama returned an empty inference response"
                    )

                metrics = OllamaUsageMetrics(
                    prompt_eval_count=_optional_int(
                        payload.get("prompt_eval_count")
                    ),
                    eval_count=_optional_int(payload.get("eval_count")),
                    total_duration_ns=_optional_int(
                        payload.get("total_duration")
                    ),
                    response_time_ms=round(response_time_ms, 3),
                )
                result = OllamaInferenceResult(
                    reply=reply,
                    model=model,
                    metrics=metrics,
                )
                logger.info(
                    "Ollama inference completed",
                    extra={
                        "model": model,
                        "response_time_ms": metrics.response_time_ms,
                        "prompt_eval_count": metrics.prompt_eval_count,
                        "eval_count": metrics.eval_count,
                    },
                )
                return result
            except (OllamaTimeoutError, OllamaUnavailableError) as exc:
                attempt += 1
                if attempt > settings.ollama_max_retries:
                    logger.error(
                        "Ollama inference failed after retries",
                        extra={"model": model, "attempts": attempt},
                    )
                    raise exc
                logger.warning(
                    "Retrying Ollama inference",
                    extra={
                        "model": model,
                        "attempt": attempt,
                        "max_retries": settings.ollama_max_retries,
                    },
                )
                time.sleep(settings.ollama_retry_delay_seconds)
            except OllamaError:
                raise


def _optional_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    return None

