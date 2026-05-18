"""
Aarama E-Invoicing Platform — FastAPI Application
Project Airborne Session 04
einvoice yes
"""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import get_settings
from app.database import engine, async_session
from app.middleware import RateLimitMiddleware, RateLimitConfig
from app.api import (
    invoice_router,
    dashboard_router,
    vendor_router,
    exception_router,
    analytics_router,
    audit_router,
    ai_resolver_router,
    reports_router,
    platform_router,
    webhook_inbound_router,
    auth_router,
)
from app.api.bulk import router as bulk_router

settings = get_settings()

SCRIPTS_DIR = Path("/app/scripts")


async def _run_sql_file(session, filepath: Path):
    """Execute a SQL file against the database."""
    sql = filepath.read_text()
    # Split on semicolons, skip empty/comment-only statements
    for stmt in sql.split(";"):
        stmt = stmt.strip()
        if not stmt or stmt.startswith("--"):
            continue
        # Skip PostgreSQL-specific commands that need special handling
        if any(
            kw in stmt.upper()
            for kw in [
                "CREATE EXTENSION",
                "CREATE ROLE",
                "DO $$",
                "CREATE OR REPLACE FUNCTION",
                "CREATE TRIGGER",
                "LANGUAGE PLPGSQL",
                "ALTER TABLE",
                "CREATE POLICY",
                "GRANT",
                "FORCE ROW",
            ]
        ):
            continue
        try:
            await session.execute(text(stmt))
        except Exception as e:
            # Log but don't crash on duplicate/existing objects
            if "already exists" not in str(e).lower():
                print(f"SQL warning: {e}")


async def _init_db():
    """Run schema + seed on first startup if tables don't exist."""
    async with async_session() as session:
        # Check if tenants table exists
        try:
            result = await session.execute(text("SELECT COUNT(*) FROM tenants"))
            count = result.scalar()
            if count and count > 0:
                print(f"✓ Database already initialized ({count} tenants)")
                return
        except Exception:
            pass  # Table doesn't exist, need to init

        print("⚙ Initializing database...")

        # Run raw SQL files directly for full PostgreSQL compatibility
        for filename in [
            "001_schema.sql",
            "002_rls_policies.sql",
            "003_indexes.sql",
            "004_seed_data.sql",
        ]:
            filepath = SCRIPTS_DIR / filename
            if filepath.exists():
                sql = filepath.read_text()
                try:
                    await session.execute(text(sql))
                    await session.commit()
                    print(f"  ✓ {filename}")
                except Exception as e:
                    await session.rollback()
                    print(f"  ⚠ {filename}: {e}")
            else:
                print(f"  ✗ {filename} not found")

        print("✓ Database initialized")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init DB + observability. Shutdown: dispose engine."""
    await _init_db()
    yield
    await engine.dispose()


OPENAPI_TAGS = [
    {
        "name": "Invoices",
        "description": "Invoice CRUD, revalidation, and ASP submission",
    },
    {
        "name": "Sandbox Validation",
        "description": "Stateless PINT-AE validation — no auth or DB required. 140+ rules across 5 categories.",
    },
    {
        "name": "AI Exception Resolver",
        "description": "AI-powered validation failure resolution. Groq (default) + Anthropic fallback. Deterministic fixes for ~60% of failures, LLM analysis for the rest.",
    },
    {"name": "Dashboard", "description": "KPIs, charts, and activity feed"},
    {"name": "Vendors", "description": "Vendor master data and performance metrics"},
    {
        "name": "Exceptions",
        "description": "Validation exceptions, AI resolution, and manual review",
    },
    {
        "name": "Analytics",
        "description": "VAT summaries, processing metrics, and compliance stats",
    },
    {
        "name": "Audit Trail",
        "description": "Immutable audit log for all entity changes",
    },
    {
        "name": "Bulk Upload",
        "description": "CSV/Excel bulk import with automatic validation. Download templates, upload files, get per-row results.",
    },
    {
        "name": "ERP Connectors",
        "description": "Import invoices from Zoho Books, Tally Prime, SAP B1. Test connections, map fields, sync data.",
    },
    {
        "name": "Compliance Reports",
        "description": "FTA invoice register, VAT return summary, compliance scorecard. CSV export supported.",
    },
]

# Docs are disabled in production unless explicitly re-enabled (e.g. under NDA
# for a partner technical evaluation). This prevents the full API surface —
# endpoint list, field names, schema, rule descriptions — from being publicly
# accessible to a potential competitor.
_docs_url   = "/docs"   if settings.DOCS_ENABLED else None
_redoc_url  = "/redoc"  if settings.DOCS_ENABLED else None
_openapi_url = "/openapi.json" if settings.DOCS_ENABLED else None

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="UAE e-invoicing compliance and CFO intelligence platform.",
    lifespan=lifespan,
    docs_url=_docs_url,
    redoc_url=_redoc_url,
    openapi_url=_openapi_url,
    openapi_tags=OPENAPI_TAGS,
    contact={"name": "Aarama Ventures", "email": "api@aarama.ae"},
    license_info={"name": "Proprietary"},
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://192.168.144.1:3000",
        "http://e-invoice.aarama.in",
        "https://e-invoice.aarama.in",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate Limiting
_rl_config = RateLimitConfig(
    redis_url=settings.REDIS_URL,
    default_rpm=60,
    api_key_default_rpm=100,
    enabled=settings.AARAMA_ENV != "test",
)
app.add_middleware(RateLimitMiddleware, config=_rl_config)
# Store session factory in app.state so middleware can access it
app.state.db_session_factory = async_session

# Observability: Prometheus metrics, structured logging, Sentry, request tracing
from app.services.observability import init_observability

init_observability(app)

# Mount all routers
PREFIX = settings.API_PREFIX
app.include_router(invoice_router, prefix=PREFIX)
app.include_router(ai_resolver_router, prefix=PREFIX)
app.include_router(dashboard_router, prefix=PREFIX)
app.include_router(vendor_router, prefix=PREFIX)
app.include_router(exception_router, prefix=PREFIX)
app.include_router(analytics_router, prefix=PREFIX)
app.include_router(audit_router, prefix=PREFIX)
app.include_router(reports_router, prefix=PREFIX)
app.include_router(platform_router, prefix=PREFIX)
app.include_router(webhook_inbound_router, prefix=PREFIX)
app.include_router(auth_router, prefix=PREFIX)
app.include_router(bulk_router, prefix=PREFIX)


@app.get("/health")
async def health():
    """Health check for K8s probes + platform status."""
    import os

    db_ok = False
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    return {
        "status": "healthy" if db_ok else "degraded",
        "version": settings.APP_VERSION,
        "environment": settings.AARAMA_ENV,
        "services": {
            "database": db_ok,
            "auth0": settings.auth0_configured,
            "asp_provider": settings.ASP_PROVIDER,
            "email": settings.EMAIL_PROVIDER,
            "ocr": settings.OCR_PROVIDER,
            "ai_resolver": bool(settings.GROQ_API_KEY or settings.ANTHROPIC_API_KEY),
            "celery": _celery_ping(),
        },
    }


def _celery_ping() -> bool:
    try:
        from app.tasks import app as celery_app

        insp = celery_app.control.inspect(timeout=0.5)
        return bool(insp.ping())
    except Exception:
        return False


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "engine": "PINT-AE Validation Engine v3.0",
        "rules": "140+",
        "docs": "/docs",
        "redoc": "/redoc",
        "sandbox": "/api/v1/invoices/validate/sandbox",
        "ai_resolver": "/api/v1/ai/resolve",
        "ai_demo": "/api/v1/ai/resolve/demo",
        "ai_status": "/api/v1/ai/status",
        "engine_info": "/api/v1/invoices/engine/info",
    }
