"""Signed public chat conversation identifiers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

from backend.app.core.config import get_settings

_development_secret = secrets.token_hex(32)


def _secret() -> str:
    settings = get_settings()
    secret = settings.chat_session_secret or settings.jwt_secret_key
    if not secret:
        if settings.app_env == "production":
            raise RuntimeError(
                "CHAT_SESSION_SECRET or JWT_SECRET_KEY is required"
            )
        secret = _development_secret
    return secret


def issue_chat_session_id() -> str:
    raw = secrets.token_urlsafe(32)
    payload = base64.urlsafe_b64encode(raw.encode("ascii")).decode(
        "ascii"
    ).rstrip("=")
    signature = hmac.new(
        _secret().encode("utf-8"),
        payload.encode("ascii"),
        hashlib.sha256,
    ).digest()
    digest = base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")
    return f"{payload}.{digest}"


def verify_chat_session_id(value: str) -> bool:
    if not value or len(value) > 512:
        return False
    try:
        payload, digest = value.rsplit(".", 1)
        actual = hmac.new(
            _secret().encode("utf-8"),
            payload.encode("ascii"),
            hashlib.sha256,
        ).digest()
        supplied = base64.urlsafe_b64decode(
            digest + "=" * (-len(digest) % 4)
        )
    except (ValueError, UnicodeEncodeError):
        return False
    return hmac.compare_digest(actual, supplied)
