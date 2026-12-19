"""Health and readiness endpoints."""

import httpx
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from ai_services.ollama.client import OllamaClient
from ai_services.ollama.errors import OllamaError
from backend.app.core.config import get_settings
from database.supabase.monitor import DatabaseMonitor

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def readiness() -> JSONResponse:
    checks: dict[str, str] = {}
    healthy = True
    try:
        DatabaseMonitor().health()
        checks["supabase"] = "ok"
    except Exception:
        healthy = False
        checks["supabase"] = "unavailable"
    settings = get_settings()
    if settings.ai_primary_provider.casefold() == "gemini":
        try:
            if not settings.gemini_api_key:
                raise RuntimeError("Gemini API key is not configured")
            url = (
                settings.gemini_base_url.rstrip("/")
                + "/v1beta/models/"
                + settings.gemini_model.strip()
            )
            response = httpx.get(
                url,
                params={"key": settings.gemini_api_key},
                timeout=settings.gemini_timeout_seconds,
            )
            response.raise_for_status()
            checks["gemini"] = "ok"
        except Exception:
            healthy = False
            checks["gemini"] = "unavailable"
    else:
        try:
            OllamaClient().list_models()
            checks["ollama"] = "ok"
        except OllamaError:
            healthy = False
            checks["ollama"] = "unavailable"
    status_code = (
        status.HTTP_200_OK
        if healthy
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if healthy else "degraded",
            "checks": checks,
            "detail": (
                "Supabase and the configured primary AI provider are required."
            ),
        },
    )

