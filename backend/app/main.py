"""FastAPI application factory and server entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from backend.app.api.routes import admin, chat, health, leads
from backend.app.core.config import get_settings
from backend.app.core.logging import configure_logging
from backend.app.core.middleware import SecurityHeadersMiddleware
from backend.app.core.rate_limit import limiter


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    if settings.app_env == "production":
        missing = [
            name
            for name, value in (
                ("SUPABASE_URL", settings.supabase_url),
                ("SUPABASE_SERVICE_ROLE_KEY", settings.supabase_service_role_key),
                ("SUPABASE_JWT_SECRET", settings.supabase_jwt_secret),
                ("JWT_SECRET_KEY", settings.jwt_secret_key),
                ("CHAT_SESSION_SECRET", settings.chat_session_secret),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(
                "Production configuration missing: " + ", ".join(missing)
            )

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url="/redoc" if settings.app_env != "production" else None,
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=(
            settings.allowed_origins
            if settings.allowed_origins
            else (
                [
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                ]
                if settings.app_env != "production"
                else []
            )
        ),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.add_middleware(
        SecurityHeadersMiddleware,
        is_production=settings.app_env == "production",
    )
    app.include_router(health.router)
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(leads.router, prefix="/api/v1")
    app.include_router(admin.router, prefix="/api/v1/admin")
    return app


app = create_app()

