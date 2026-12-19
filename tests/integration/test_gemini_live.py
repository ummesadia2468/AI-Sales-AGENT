"""Live Gemini connectivity test."""

from __future__ import annotations

import pytest

from ai_services.gemini.service import GeminiInferenceService
from ai_services.ollama.models import OllamaChatMessage
from backend.app.core.config import get_settings


@pytest.mark.integration
def test_live_gemini_generation() -> None:
    settings = get_settings()
    if not settings.gemini_api_key:
        pytest.skip("GEMINI_API_KEY is not configured")

    result = GeminiInferenceService(settings=settings).generate(
        [
            OllamaChatMessage(role="system", content="Reply with exactly OK."),
            OllamaChatMessage(role="user", content="Test"),
        ]
    )

    assert result.model == settings.gemini_model
    assert result.reply
