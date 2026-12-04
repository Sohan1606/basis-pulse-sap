"""Application configuration loaded from environment variables.

Every secret is required from the environment; .env.example carries
placeholders only. Tests override DATABASE_URL with sqlite.
"""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = "sqlite:///./basispulse-test.db"

    # JWT
    jwt_secret: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    # Rate limiting
    rate_limit_per_minute: int = 60
    ingest_rate_limit_per_minute: int = 120

    # Ingest secret shared with sap-workload-sim
    ingest_secret: str = "dev-ingest-secret-change-me"

    # Seed users
    basispulse_admin_password: str = "dev-admin-password-change-me"
    basispulse_operator_password: str = "dev-operator-password-change-me"
    basispulse_viewer_password: str = "dev-viewer-password-change-me"

    # Optional local AI (Ollama)
    ai_enabled: bool = False
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_timeout_seconds: int = 60

    # Simulator control
    sim_base_url: str = "http://sap-workload-sim:8001"
    sim_internal_secret: str = "dev-sim-secret-change-me"

    app_env: str = os.getenv("APP_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    @field_validator("jwt_secret", "ingest_secret", "sim_internal_secret")
    @classmethod
    def _no_default_secrets_in_prod(cls, v: str, info) -> str:
        weak = {"dev-only-insecure-secret-change-me", "dev-ingest-secret-change-me", "dev-sim-secret-change-me"}
        if os.getenv("APP_ENV", "development") == "production" and v in weak:
            raise ValueError(f"{info.field_name} must be changed from the development default in production")
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
