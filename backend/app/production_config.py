"""
Aarama E-Invoicing — Multi-Tenant Production Config (Session 19)
Environment-aware configuration with per-tenant isolation.

Environments:
  - development: SQLite/local, DEV_TENANT, console email
  - staging: Postgres, Auth0 dev tenant, SendGrid sandbox
  - production: Postgres + RLS, Auth0, SendGrid, Redis, Celery

Tenant isolation:
  - Row-Level Security (RLS) in Postgres
  - Tenant-scoped API keys
  - Separate Redis key prefixes per tenant
"""

import os
from dataclasses import dataclass, field
from enum import Enum
from functools import lru_cache
from typing import Optional


class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


@dataclass
class DatabaseConfig:
    url: str = ""
    pool_size: int = 5
    max_overflow: int = 10
    pool_timeout: int = 30
    echo: bool = False
    rls_enabled: bool = False

    @classmethod
    def for_env(cls, env: Environment) -> "DatabaseConfig":
        if env == Environment.DEVELOPMENT:
            return cls(
                url=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./aarama_dev.db"),
                pool_size=2,
                echo=True,
                rls_enabled=False,
            )
        elif env == Environment.STAGING:
            return cls(
                url=os.getenv(
                    "DATABASE_URL",
                    "postgresql+asyncpg://aarama:aarama@localhost:5432/aarama_staging",
                ),
                pool_size=5,
                echo=False,
                rls_enabled=True,
            )
        else:
            return cls(
                url=os.getenv(
                    "DATABASE_URL",
                    "postgresql+asyncpg://aarama:aarama@localhost:5432/aarama_prod",
                ),
                pool_size=20,
                max_overflow=30,
                echo=False,
                rls_enabled=True,
            )


@dataclass
class RedisConfig:
    url: str = "redis://localhost:6379/0"
    key_prefix: str = "aarama:"
    session_ttl: int = 3600
    cache_ttl: int = 300

    @classmethod
    def for_env(cls, env: Environment) -> "RedisConfig":
        return cls(
            url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            key_prefix=f"aarama:{env.value}:",
            session_ttl=3600 if env == Environment.PRODUCTION else 86400,
            cache_ttl=300 if env == Environment.PRODUCTION else 60,
        )


@dataclass
class CORSConfig:
    allowed_origins: list[str] = field(default_factory=list)
    allow_credentials: bool = True
    allowed_methods: list[str] = field(default_factory=lambda: ["*"])
    allowed_headers: list[str] = field(default_factory=lambda: ["*"])

    @classmethod
    def for_env(cls, env: Environment) -> "CORSConfig":
        if env == Environment.DEVELOPMENT:
            return cls(allowed_origins=["*"])
        elif env == Environment.STAGING:
            return cls(
                allowed_origins=[
                    "*",
                ]
            )
        else:
            return cls(
                allowed_origins=[
                    "*",
                ]
            )


@dataclass
class SecurityConfig:
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 60
    api_key_hash_algo: str = "sha256"
    auth0_domain: str = ""
    auth0_audience: str = ""
    rate_limit_per_minute: int = 100
    max_upload_mb: int = 10

    @classmethod
    def for_env(cls, env: Environment) -> "SecurityConfig":
        return cls(
            jwt_secret=os.getenv(
                "JWT_SECRET",
                "dev-secret-change-me" if env == Environment.DEVELOPMENT else "",
            ),
            jwt_expiry_minutes=480 if env == Environment.DEVELOPMENT else 60,
            auth0_domain=os.getenv("AUTH0_DOMAIN", ""),
            auth0_audience=os.getenv("AUTH0_AUDIENCE", ""),
            rate_limit_per_minute=1000 if env == Environment.DEVELOPMENT else 100,
            max_upload_mb=50 if env == Environment.DEVELOPMENT else 10,
        )


@dataclass
class ASPConfig:
    provider: str = "sandbox"
    api_key: str = ""
    base_url: str = ""
    participant_id: str = ""
    timeout_secs: int = 30

    @classmethod
    def for_env(cls, env: Environment) -> "ASPConfig":
        if env == Environment.PRODUCTION:
            return cls(
                provider=os.getenv("ASP_PROVIDER", "cleartax"),
                api_key=os.getenv("ASP_API_KEY", ""),
                base_url=os.getenv("ASP_BASE_URL", ""),
                participant_id=os.getenv("ASP_PARTICIPANT_ID", ""),
            )
        return cls(provider="sandbox", base_url="https://sandbox.peppol.ae/api/v1")


@dataclass
class LLMConfig:
    provider: str = "groq"
    groq_api_key: str = ""
    anthropic_api_key: str = ""
    temperature: float = 0.1
    timeout: int = 30

    @classmethod
    def for_env(cls, env: Environment) -> "LLMConfig":
        return cls(
            provider=os.getenv("LLM_PROVIDER", "groq"),
            groq_api_key=os.getenv("GROQ_API_KEY", ""),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        )


@dataclass
class EmailConfig:
    provider: str = "console"
    sendgrid_api_key: str = ""
    from_email: str = "notifications@aarama.ae"

    @classmethod
    def for_env(cls, env: Environment) -> "EmailConfig":
        if env == Environment.PRODUCTION:
            return cls(
                provider="sendgrid",
                sendgrid_api_key=os.getenv("SENDGRID_API_KEY", ""),
            )
        return cls(provider="console")


@dataclass
class OCRConfig:
    provider: str = "tesseract"
    azure_endpoint: str = ""
    azure_key: str = ""

    @classmethod
    def for_env(cls, env: Environment) -> "OCRConfig":
        if os.getenv("AZURE_DI_ENDPOINT"):
            return cls(
                provider="azure",
                azure_endpoint=os.getenv("AZURE_DI_ENDPOINT", ""),
                azure_key=os.getenv("AZURE_DI_KEY", ""),
            )
        return cls(provider="tesseract")


# ═══════════════════════════════════════════════════════════
# MASTER CONFIG
# ═══════════════════════════════════════════════════════════


@dataclass
class AaramaConfig:
    """Master configuration — all sub-configs for a given environment."""

    env: Environment
    app_name: str = "Aarama E-Invoicing Platform"
    app_version: str = "2.1.3"
    api_prefix: str = "/api/v1"
    debug: bool = False

    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    cors: CORSConfig = field(default_factory=CORSConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    asp: ASPConfig = field(default_factory=ASPConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    email: EmailConfig = field(default_factory=EmailConfig)
    ocr: OCRConfig = field(default_factory=OCRConfig)

    @classmethod
    def load(cls, env_name: Optional[str] = None) -> "AaramaConfig":
        """Load configuration for the given environment."""
        env_str = env_name or os.getenv("AARAMA_ENV", "development")
        env = {
            "development": Environment.DEVELOPMENT,
            "staging": Environment.STAGING,
            "production": Environment.PRODUCTION,
        }.get(env_str.lower(), Environment.DEVELOPMENT)

        return cls(
            env=env,
            debug=env == Environment.DEVELOPMENT,
            database=DatabaseConfig.for_env(env),
            redis=RedisConfig.for_env(env),
            cors=CORSConfig.for_env(env),
            security=SecurityConfig.for_env(env),
            asp=ASPConfig.for_env(env),
            llm=LLMConfig.for_env(env),
            email=EmailConfig.for_env(env),
            ocr=OCRConfig.for_env(env),
        )


@lru_cache
def get_config() -> AaramaConfig:
    """Singleton config loader."""
    return AaramaConfig.load()


# ═══════════════════════════════════════════════════════════
# TENANT CONTEXT (runtime per-request)
# ═══════════════════════════════════════════════════════════


@dataclass
class TenantContext:
    """Runtime context for tenant-scoped operations."""

    tenant_id: str
    tenant_name: str = ""
    tenant_trn: str = ""
    plan: str = "standard"  # free, standard, enterprise
    features: dict = field(default_factory=dict)
    limits: dict = field(
        default_factory=lambda: {
            "invoices_per_month": 1000,
            "bulk_upload_max": 500,
            "api_calls_per_minute": 100,
            "ai_resolutions_per_month": 200,
        }
    )

    @classmethod
    def enterprise(cls, tenant_id: str) -> "TenantContext":
        return cls(
            tenant_id=tenant_id,
            plan="enterprise",
            limits={
                "invoices_per_month": 100000,
                "bulk_upload_max": 10000,
                "api_calls_per_minute": 1000,
                "ai_resolutions_per_month": 10000,
            },
            features={
                "ocr": True,
                "ai_resolver": True,
                "pdf_reports": True,
                "email_alerts": True,
            },
        )
