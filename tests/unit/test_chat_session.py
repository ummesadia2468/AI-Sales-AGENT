import pytest

from backend.app.core.chat_session import (
    issue_chat_session_id,
    verify_chat_session_id,
)
from backend.app.core.config import get_settings


@pytest.mark.unit
def test_chat_sessions_are_signed_and_verifiable(monkeypatch) -> None:
    monkeypatch.setenv("CHAT_SESSION_SECRET", "test-chat-session-secret")
    get_settings.cache_clear()
    issued = issue_chat_session_id()

    assert verify_chat_session_id(issued)
    assert not verify_chat_session_id(issued + "tampered")

    get_settings.cache_clear()
