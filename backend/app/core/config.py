"""Environment-backed application configuration."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Texitech AI Sales Representative"
    app_version: str = "0.1.0"
    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    allowed_origins: list[str] = Field(default_factory=list)

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_db_password: str = ""

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "auto"
    ollama_timeout_seconds: float = 60
    ollama_max_retries: int = 2
    ollama_retry_delay_seconds: float = 0.5
    ai_primary_provider: str = "ollama"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3-flash-preview"
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    gemini_timeout_seconds: float = 60

    chroma_persist_directory: str = "./data/chroma"
    chroma_collection: str = "texitech_sales_knowledge"
    texitech_inquiry_form_url: str = (
        "https://www.texitech.com/ai-sale-agent/"
    )
    texitech_inquiry_form_staging_url: str = ""
    texitech_inquiry_form_embed_supported: bool = True
    texitech_inquiry_webhook_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_secret_key: str = ""
    chat_session_secret: str = ""

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                import json

                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [
                        item
                        for item in parsed
                        if isinstance(item, str)
                    ]
            return [
                item.strip()
                for item in stripped.split(",")
                if item.strip()
            ]
        if isinstance(value, list):
            return [
                item
                for item in value
                if isinstance(item, str)
            ]
        return []

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

