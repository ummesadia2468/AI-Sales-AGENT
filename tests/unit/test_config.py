"""Configuration unit tests."""

import pytest

from backend.app.core.config import Settings


@pytest.mark.unit
def test_settings_defaults_are_safe() -> None:
    settings = Settings()
    assert settings.app_env == "development"
    assert settings.ollama_base_url == "http://127.0.0.1:11434"

