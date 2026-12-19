"""Reusable FastAPI dependencies for authorization and database access."""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from auth.service import AuthenticatedUser, AuthService
from backend.app.core.config import Settings, get_settings
from database.supabase.client import SupabaseClient


def settings_dependency() -> Settings:
    return get_settings()


def require_authenticated_user(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> AuthenticatedUser:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is required",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A bearer token is required",
        )

    try:
        return AuthService().verify_token(token)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token",
        ) from exc


def require_developer(
    user: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
) -> AuthenticatedUser:
    try:
        client = SupabaseClient().create()
        role_rows = (
            client.table("user_roles")
            .select("role_id")
            .eq("user_id", user.id)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authorization service is temporarily unavailable",
        ) from exc
    role_ids = [
        row["role_id"]
        for row in role_rows.data
        if isinstance(row, dict) and isinstance(row.get("role_id"), str)
    ]
    if not role_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Developer role is required",
        )

    role_response = (
        client.table("roles")
        .select("name")
        .in_("id", role_ids)
        .execute()
    )
    role_names = {
        row["name"]
        for row in role_response.data
        if isinstance(row, dict) and isinstance(row.get("name"), str)
    }
    if "developer" not in role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Developer role is required",
        )
    return user


def require_dashboard_reader(
    user: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
) -> AuthenticatedUser:
    try:
        client = SupabaseClient().create()
        role_rows = (
            client.table("user_roles")
            .select("role_id")
            .eq("user_id", user.id)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authorization service is temporarily unavailable",
        ) from exc
    role_ids = [
        row["role_id"]
        for row in role_rows.data
        if isinstance(row, dict) and isinstance(row.get("role_id"), str)
    ]
    if not role_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CEO or Developer role is required",
        )

    role_response = (
        client.table("roles")
        .select("name")
        .in_("id", role_ids)
        .execute()
    )
    role_names = {
        row["name"]
        for row in role_response.data
        if isinstance(row, dict) and isinstance(row.get("name"), str)
    }
    if not role_names.intersection({"developer", "ceo"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CEO or Developer role is required",
        )
    return user


def require_dashboard_role(
    user: AuthenticatedUser,
) -> str:
    try:
        client = SupabaseClient().create()
        role_rows = (
            client.table("user_roles")
            .select("role_id")
            .eq("user_id", user.id)
            .execute()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authorization service is temporarily unavailable",
        ) from exc
    role_ids = [
        row["role_id"]
        for row in role_rows.data
        if isinstance(row, dict) and isinstance(row.get("role_id"), str)
    ]
    role_response = (
        client.table("roles")
        .select("name")
        .in_("id", role_ids)
        .execute()
    )
    names = {
        row["name"]
        for row in role_response.data
        if isinstance(row, dict) and isinstance(row.get("name"), str)
    }
    if "developer" in names:
        return "developer"
    if "ceo" in names:
        return "ceo"
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="CEO or Developer role is required",
    )

