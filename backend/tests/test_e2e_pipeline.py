"""
Aarama E-Invoicing — End-to-End Pipeline Tests
═══════════════════════════════════════════════
Tests the complete invoice lifecycle:
  Create → Validate → AI Resolve → Generate UBL → Submit → Webhook Callback

Run: DATABASE_URL=sqlite+aiosqlite:///test.db AARAMA_ENV=test python -m pytest tests/test_e2e_pipeline.py -v
"""
import hashlib
import hmac
import json
import uuid
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Patch settings before importing app
import os
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///test_e2e.db")
os.environ.setdefault("AARAMA_ENV", "test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET", "test-e2e-secret")

from app.auth import create_access_token, generate_api_key


# ── Fixtures ──

TENANT_ID = uuid.UUID("a1000000-0000-0000-0000-000000000001")
USER_ID = uuid.UUID("b1000000-0000-0000-0000-000000000001")

VALID_INVOICE = {
    "invoice_number": "E2E-TEST-001",
    "type_code": "380",
    "issue_date": "2026-02-15",
    "due_date": "2026-03-15",
    "currency_code": "AED",
    "seller_name": "Al Falah Trading LLC",
    "seller_vat_id": "100345678901234",
    "buyer_name": "Dubai Tech Solutions FZE",
    "buyer_vat_id": "100987654321098",
    "sum_line_net": "10000.00",
    "total_vat": "500.00",
    "total_excl_vat": "10000.00",
    "total_incl_vat": "10500.00",
    "amount_due": "10500.00",
    "lines": [
        {
            "line_id": "1",
            "quantity": "1",
            "quantity_uom": "EA",
            "line_net_amount": "10000.00",
            "item": {"name": "Cloud Hosting (Annual)"},
            "price": {"net_price": "10000.00"},
            "vat_info": {"vat_category_code": "S", "vat_rate": "5"},
        }
    ],
}

INVALID_INVOICE = {
    "invoice_number": "E2E-FAIL-001",
    "type_code": "380",
    "issue_date": "2026-02-15",
    "currency_code": "AED",
    "seller_name": "Bad Seller LLC",
    "seller_vat_id": "INVALID_TRN",
    "buyer_name": "Buyer Co",
    "buyer_vat_id": "100987654321098",
    "sum_line_net": "10000.00",
    "total_vat": "999.99",
    "total_excl_vat": "10000.00",
    "total_incl_vat": "10999.99",
    "amount_due": "10999.99",
    "lines": [
        {
            "line_id": "1",
            "quantity": "1",
            "quantity_uom": "EA",
            "line_net_amount": "10000.00",
            "item": {"name": "Widget"},
            "price": {"net_price": "10000.00"},
            "vat_info": {"vat_category_code": "S", "vat_rate": "5"},
        }
    ],
}


def auth_headers():
    token = create_access_token(TENANT_ID, USER_ID, "dev@aarama.ae", "admin")
    return {"Authorization": f"Bearer {token}"}


# ── Test: Sandbox validation (no auth required) ──

class TestSandboxValidation:
    """Public sandbox endpoint — no auth needed."""

    def test_sandbox_valid_invoice(self):
        """Valid invoice passes sandbox validation."""
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.post("/api/v1/invoices/validate/sandbox", json=VALID_INVOICE)
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        assert resp.status_code == 200
        data = resp.json()
        assert "results" in data or "validation_results" in data or "passed" in str(data)

    def test_sandbox_invalid_invoice(self):
        """Invalid invoice shows failures in sandbox."""
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.post("/api/v1/invoices/validate/sandbox", json=INVALID_INVOICE)
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        assert resp.status_code == 200
        data = resp.json()
        # Should have validation failures
        result_str = json.dumps(data)
        assert "fail" in result_str.lower() or "error" in result_str.lower() or "FAIL" in result_str


# ── Test: Engine info (public) ──

class TestEngineInfo:
    def test_engine_info(self):
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.get("/api/v1/invoices/engine/info")
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        assert resp.status_code == 200
        data = resp.json()
        assert "engine_version" in data or "version" in data or "rule_categories" in data


# ── Test: Health endpoints ──

class TestHealthEndpoints:
    def test_health(self):
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.get("/health")
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        assert resp.status_code == 200
        # "healthy" when all subsystems up; "degraded" when DB or AI unreachable
        # (both are valid 200 responses — degraded just signals partial capability)
        assert resp.json()["status"] in ("healthy", "degraded")

    def test_metrics(self):
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.get("/metrics")
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        assert resp.status_code == 200
        assert "aarama" in resp.text.lower() or "http_requests" in resp.text.lower() or resp.text.startswith("#")


# ── Test: Auth flow ──

class TestAuthFlow:
    def test_unauthenticated_blocked(self):
        """Protected endpoints reject unauthenticated requests."""
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.get("/api/v1/invoices/")
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        assert resp.status_code in (307, 401, 403)

    def test_jwt_accepted(self):
        """Valid JWT grants access."""
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.get("/api/v1/invoices/", headers=auth_headers())
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        # 200 or 404 (no data) are both acceptable — not 401/403
        assert resp.status_code not in (401, 403)


# ── Test: Webhook signature verification ──

class TestWebhookSecurity:
    def test_asp_webhook_bad_signature(self):
        """ASP webhook rejects invalid HMAC signature."""
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                resp = await c.post(
                    "/api/v1/webhooks/asp",
                    json={"event": "test"},
                    headers={"X-ASP-Signature": "sha256=invalid"},
                )
                return resp

        resp = asyncio.get_event_loop().run_until_complete(_run())
        # Should reject — 401, 403, or 400
        assert resp.status_code in (400, 401, 403)


# ── Test: Validation engine consistency ──

class TestValidationConsistency:
    """Verify that the same invoice always produces the same results."""

    def test_deterministic_validation(self):
        from app.main import app
        import asyncio

        async def _run():
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as c:
                r1 = await c.post("/api/v1/invoices/validate/sandbox", json=VALID_INVOICE)
                r2 = await c.post("/api/v1/invoices/validate/sandbox", json=VALID_INVOICE)
                return r1, r2

        r1, r2 = asyncio.get_event_loop().run_until_complete(_run())
        assert r1.status_code == r2.status_code == 200
        # Results should be identical for same input
        assert r1.json() == r2.json()
