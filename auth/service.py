"""Supabase Auth JWT verification."""

from dataclasses import dataclass
from typing import cast

import httpx
from jose import JWTError, jwt

from backend.app.core.config import Settings, get_settings


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    email: str | None
    claims: dict[str, object]


@dataclass
class AuthService:
    settings: Settings | None = None

    def verify_token(self, token: str) -> AuthenticatedUser:
        settings = self.settings or get_settings()
        try:
            claims = self._decode_token(token, settings)
        except JWTError as exc:
            raise ValueError("Invalid Supabase access token") from exc

        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise ValueError("Supabase access token has no subject")

        email = claims.get("email")
        return AuthenticatedUser(
            id=subject,
            email=email if isinstance(email, str) else None,
            claims=claims,
        )

    def _decode_token(
        self,
        token: str,
        settings: Settings,
    ) -> dict[str, object]:
        if settings.supabase_jwt_secret:
            try:
                return cast(
                    dict[str, object],
                    jwt.decode(
                        token,
                        settings.supabase_jwt_secret,
                        algorithms=[settings.jwt_algorithm],
                        audience="authenticated",
                    ),
                )
            except JWTError:
                pass

        if not settings.supabase_url:
            raise JWTError("Supabase URL is not configured")
        response = httpx.get(
            f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json",
            timeout=10,
        )
        response.raise_for_status()
        body = response.json()
        keys = body.get("keys")
        if not isinstance(keys, list):
            raise JWTError("Supabase JWKS has no keys")

        header = jwt.get_unverified_header(token)
        key_id = header.get("kid")
        algorithm = header.get("alg")
        matching = [
            key
            for key in keys
            if isinstance(key, dict)
            and (key_id is None or key.get("kid") == key_id)
        ]
        if not matching:
            raise JWTError("Supabase signing key was not found")
        return cast(
            dict[str, object],
            jwt.decode(
                token,
                matching[0],
                algorithms=[
                    algorithm
                    if isinstance(algorithm, str)
                    else "RS256"
                ],
                audience="authenticated",
                issuer=f"{settings.supabase_url.rstrip('/')}/auth/v1",
            ),
        )

