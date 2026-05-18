"""
Aarama E-Invoicing Platform — Test Configuration
Pytest fixtures for async testing with SQLAlchemy + FastAPI
"""
import asyncio
import sys
import os
import uuid

# Add app/services to sys.path so standalone service tests can import modules
# (e.g. "from ubl_generator import ...") without needing the full app stack.
_services_path = os.path.join(os.path.dirname(__file__), "..", "app", "services")
if _services_path not in sys.path:
    sys.path.insert(0, _services_path)
from datetime import date, datetime
from decimal import Decimal

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import (
    AsyncSession, async_sessionmaker, create_async_engine,
)
from sqlalchemy import text

from app.database import Base, get_db
from app.main import app

# Test database URL — uses same PG but different DB
import os as _os
TEST_DB_URL = _os.environ.get("DATABASE_URL", "").replace(
    "/aarama_einvoice", "/aarama_einvoice_test"
) or "postgresql+asyncpg://aarama:aarama_secret@db:5432/aarama_einvoice_test"

test_engine = create_async_engine(TEST_DB_URL, echo=False)
test_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

DEV_TENANT = uuid.UUID("a1000000-0000-0000-0000-000000000001")


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db():
    """Create tables once for the test session.
    Skips silently if the database is unreachable — unit tests don't need it.
    """
    _db_available = False
    try:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
            # Seed minimum data: one tenant
            await conn.execute(text(f"""
                INSERT INTO tenants (id, name, trn, email, plan)
                VALUES ('{DEV_TENANT}', 'Aarama Test Corp', '100234567890003', 'test@aarama.ai', 'enterprise')
                ON CONFLICT DO NOTHING
            """))
        _db_available = True
    except Exception as _e:
        import warnings
        warnings.warn(f"Test DB unavailable — integration tests will skip, unit tests unaffected. ({_e})")

    yield

    if _db_available:
        try:
            async with test_engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
            await test_engine.dispose()
        except Exception:
            pass
@pytest_asyncio.fixture
async def db_session():
    """Per-test database session with rollback. Skips if DB unreachable."""
    try:
        async with test_session() as session:
            yield session
            await session.rollback()
    except Exception as _e:
        pytest.skip(f"Database unavailable: {_e}")


@pytest_asyncio.fixture
async def client():
    """FastAPI test client using test database. Skips if DB unreachable."""
    # Probe DB first — skip the test cleanly rather than failing inside the request handler
    try:
        async with test_engine.connect() as _conn:
            pass
    except Exception as _e:
        pytest.skip(f"Database unavailable: {_e}")

    async def _override_db():
        async with test_session() as session:
            yield session

    app.dependency_overrides[get_db] = _override_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ────────────────────────────────────────────
# Factory Fixtures
# ────────────────────────────────────────────
def make_invoice_payload(
    invoice_number: str = "TEST-INV-001",
    doc_type: str = "380",
    currency: str = "AED",
    lines: int = 2,
) -> dict:
    """Generate a valid invoice creation payload."""
    return {
        "invoice_number": invoice_number,
        "document_type_code": doc_type,
        "invoice_date": str(date.today()),
        "due_date": str(date(2026, 3, 31)),
        "currency_code": currency,
        "buyer_name": "Emirates Global Solutions LLC",
        "buyer_trn": "100987654321001",
        "source_type": "api",
        "lines": [
            {
                "description": f"IT Consulting Services - Phase {i}",
                "item_code": f"SVC-{i:03d}",
                "quantity": "10",
                "unit_price": "5000.00",
                "vat_category": "S",
                "vat_rate": "5.00",
            }
            for i in range(1, lines + 1)
        ],
    }


def make_vendor_payload(
    name: str = "Al Futtaim Technologies",
    trn: str = "100111222333001",
) -> dict:
    return {
        "name": name,
        "trn": trn,
        "email": "ap@alfuttaim.ae",
        "contact_person": "Ahmad Al-Rashidi",
        "city": "Dubai",
        "country_code": "AE",
    }
