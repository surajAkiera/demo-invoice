"""
Aarama E-Invoicing Platform — Configuration v3.7.0
Single source of truth for all service settings.
"""

import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    # Pydantic v2 style — replaces the deprecated `class Config:` block
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

    # ── App ──
    APP_NAME: str = "Aarama E-Invoicing Platform"
    APP_VERSION: str = "3.7.0"
    AARAMA_ENV: str = "development"  # development | staging | production
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"

    # ── Database ──
    DATABASE_URL: str = (
        "postgresql+asyncpg://aarama:aarama_secret@db:5432/aarama_einvoice"
    )
    DATABASE_ECHO: bool = False

    # ── Redis ──
    REDIS_URL: str = "redis://redis:6379/0"

    # ── CORS ──
    CORS_ORIGINS: list[str] = ["*"]

    # ── Auth (HS256 internal JWT) ──
    JWT_SECRET: str = "dev-secret-CHANGE-IN-PRODUCTION-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 60

    # ── Auth0 (RS256 OIDC) — set domain+audience to enable ──
    AUTH0_DOMAIN: str = ""
    AUTH0_AUDIENCE: str = ""
    AUTH0_ALGORITHMS: str = "RS256"
    AUTH0_NAMESPACE: str = "https://aarama.ae/"

    # ── LLM / AI Resolver (Session 11) ──
    LLM_PROVIDER: str = "groq"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"
    LLM_MAX_TOKENS: int = 4096
    LLM_TEMPERATURE: float = 0.1
    LLM_TIMEOUT: float = 30.0
    LLM_ENABLE_FALLBACK: bool = True
    LLM_FALLBACK_PROVIDER: str = "anthropic"

    # ── OCR (Session 12) ──
    OCR_PROVIDER: str = "auto"  # auto | tesseract | azure
    AZURE_DI_ENDPOINT: str = ""
    AZURE_DI_KEY: str = ""
    TESSERACT_LANG: str = "eng+ara"

    # ── Email (Session 14) ──
    EMAIL_PROVIDER: str = "console"  # console | sendgrid | smtp
    EMAIL_ENABLED: bool = True
    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "notifications@aarama.ae"
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    # ── ASP / Submission (Session 16) ──
    ASP_PROVIDER: str = "sandbox"  # sandbox | cleartax | cygnet | flick
    ASP_API_KEY: str = ""
    ASP_BASE_URL: str = ""
    ASP_PARTICIPANT_ID: str = ""
    CLEARTAX_API_KEY: str = ""
    CYGNET_CLIENT_ID: str = ""
    CYGNET_CLIENT_SECRET: str = ""
    FLICK_API_KEY: str = ""

    # ── Celery (Session 17) ──
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/0"

    # ── Pagination ──
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    @property
    def is_production(self) -> bool:
        return self.AARAMA_ENV == "production"

    @property
    def auth0_configured(self) -> bool:
        return bool(self.AUTH0_DOMAIN and self.AUTH0_AUDIENCE)

    @property
    def asp_is_real(self) -> bool:
        return self.ASP_PROVIDER != "sandbox"

    # ── Licensing / IP protection ──
    # Disable public API docs in production. Set DOCS_ENABLED=true to re-enable
    # (e.g. for a specific partner evaluation under NDA).
    DOCS_ENABLED: bool = True          # overridden to False in prod via env

    # Internal API key for privileged endpoints (/engine/info, future /admin).
    # Partners get only the sandbox endpoint — never this key.
    INTERNAL_API_KEY: str = ""          # must be set in production

    # Whether the sandbox validation endpoint exposes individual rule IDs in
    # error responses. In production set to False — return error categories
    # and messages only, not the rule ID strings (IBR-CO-15, SB-AE-007 etc.)
    # that would let a partner catalogue and replicate the rule set.
    SANDBOX_EXPOSE_RULE_IDS: bool = True  # overridden to False in prod


@lru_cache()
def get_settings() -> Settings:
    return Settings()
