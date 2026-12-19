"""Supabase Auth token verification tests."""

from datetime import UTC, datetime, timedelta

import pytest
from jose import jwt

from auth.service import AuthService
from backend.app.core.config import Settings


@pytest.mark.unit
def test_auth_service_verifies_supabase_token() -> None:
    settings = Settings(
        supabase_jwt_secret="test-secret",
        jwt_algorithm="HS256",
    )
    token = jwt.encode(
        {
            "sub": "4f80e221-f7c4-4a3d-a4e2-7c958717ac65",
            "email": "developer@example.com",
            "aud": "authenticated",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "test-secret",
        algorithm="HS256",
    )

    user = AuthService(settings=settings).verify_token(token)

    assert user.id == "4f80e221-f7c4-4a3d-a4e2-7c958717ac65"
    assert user.email == "developer@example.com"

