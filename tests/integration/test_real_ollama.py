"""Opt-in real Ollama integration test."""

import os

import pytest

from ai_services.ollama.models import OllamaChatMessage
from ai_services.ollama.service import OllamaInferenceService


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_OLLAMA_INTEGRATION") != "1",
    reason="Set RUN_OLLAMA_INTEGRATION=1 to run real Ollama inference",
)
def test_real_local_ollama_inference() -> None:
    service = OllamaInferenceService()
    models = service.detect_models()
    assert models

    result = service.generate(
        [
            OllamaChatMessage(
                role="system",
                content="Reply with one short sentence.",
            ),
            OllamaChatMessage(
                role="user",
                content="Say hello.",
            ),
        ]
    )

    assert result.reply
    assert result.model in models
    assert result.metrics.response_time_ms > 0
