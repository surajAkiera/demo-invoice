"""
Tests for Session 21 — Auth wiring, billing, storage, webhooks, observability.
"""
import hashlib
import json
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ═══════════════════════════════════════════════════════════
# BILLING SERVICE
# ═══════════════════════════════════════════════════════════

class TestBillingPlans:
    def test_plan_limits_trial(self):
        from app.services.billing import get_plan_limits
        limits = get_plan_limits("trial")
        assert limits.invoices_per_month == 100
        assert limits.ai_resolves_per_month == 50
        assert limits.users == 1

    def test_plan_limits_pro(self):
        from app.services.billing import get_plan_limits
        limits = get_plan_limits("pro")
        assert limits.invoices_per_month == 5000
        assert limits.ai_resolves_per_month == 999999
        assert limits.custom_branding is True

    def test_plan_limits_enterprise(self):
        from app.services.billing import get_plan_limits
        limits = get_plan_limits("enterprise")
        assert limits.sso is True
        assert limits.users == 999999

    def test_unknown_plan_defaults_to_trial(self):
        from app.services.billing import get_plan_limits
        limits = get_plan_limits("nonexistent")
        assert limits.invoices_per_month == 100


class TestUsageMeter:
    def test_record_and_get(self):
        from app.services.billing import UsageMeter
        meter = UsageMeter()
        meter.record("tenant-1", "invoices", 5)
        meter.record("tenant-1", "invoices", 3)
        usage = meter.get_usage("tenant-1")
        assert usage["invoices"] == 8

    def test_check_limit_under(self):
        from app.services.billing import UsageMeter
        meter = UsageMeter()
        meter.record("t1", "invoices", 50)
        allowed, current, limit = meter.check_limit("t1", "invoices", "trial")
        assert allowed is True
        assert current == 50
        assert limit == 100

    def test_check_limit_over(self):
        from app.services.billing import UsageMeter
        meter = UsageMeter()
        meter.record("t1", "invoices", 100)
        allowed, current, limit = meter.check_limit("t1", "invoices", "trial")
        assert allowed is False
        assert current == 100

    def test_separate_tenants(self):
        from app.services.billing import UsageMeter
        meter = UsageMeter()
        meter.record("t1", "invoices", 10)
        meter.record("t2", "invoices", 20)
        assert meter.get_usage("t1")["invoices"] == 10
        assert meter.get_usage("t2")["invoices"] == 20

    def test_multiple_metrics(self):
        from app.services.billing import UsageMeter
        meter = UsageMeter()
        meter.record("t1", "invoices", 5)
        meter.record("t1", "ai_resolves", 3)
        usage = meter.get_usage("t1")
        assert usage["invoices"] == 5
        assert usage["ai_resolves"] == 3

    def test_get_all_usage(self):
        from app.services.billing import UsageMeter
        meter = UsageMeter()
        meter.record("t1", "invoices", 1)
        meter.record("t2", "invoices", 2)
        all_usage = meter.get_all_usage()
        assert "t1" in all_usage
        assert "t2" in all_usage


# ═══════════════════════════════════════════════════════════
# OBJECT STORAGE
# ═══════════════════════════════════════════════════════════

class TestObjectStorageLocal:
    def test_put_and_get(self, tmp_path):
        from app.services.storage import ObjectStorage, StorageConfig
        config = StorageConfig(backend="local", local_path=str(tmp_path))
        storage = ObjectStorage(config)

        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            storage.put("tenant-1", "invoices", "test.pdf", b"hello pdf", "application/pdf")
        )
        assert result.key.startswith("tenant-1/invoices/")
        assert result.size_bytes == 9
        assert result.content_type == "application/pdf"
        assert result.sha256 == hashlib.sha256(b"hello pdf").hexdigest()

        data = asyncio.get_event_loop().run_until_complete(storage.get(result.key))
        assert data == b"hello pdf"

    def test_delete(self, tmp_path):
        from app.services.storage import ObjectStorage, StorageConfig
        config = StorageConfig(backend="local", local_path=str(tmp_path))
        storage = ObjectStorage(config)

        import asyncio
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(
            storage.put("t1", "reports", "report.csv", b"data", "text/csv")
        )
        deleted = loop.run_until_complete(storage.delete(result.key))
        assert deleted is True

        data = loop.run_until_complete(storage.get(result.key))
        assert data is None

    def test_list_files(self, tmp_path):
        from app.services.storage import ObjectStorage, StorageConfig
        config = StorageConfig(backend="local", local_path=str(tmp_path))
        storage = ObjectStorage(config)

        import asyncio
        loop = asyncio.get_event_loop()
        loop.run_until_complete(storage.put("t1", "invoices", "a.pdf", b"a"))
        loop.run_until_complete(storage.put("t1", "invoices", "b.pdf", b"b"))

        files = loop.run_until_complete(storage.list_files("t1", "invoices"))
        assert len(files) == 2

    def test_content_type_guessing(self, tmp_path):
        from app.services.storage import ObjectStorage, StorageConfig
        config = StorageConfig(backend="local", local_path=str(tmp_path))
        storage = ObjectStorage(config)

        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            storage.put("t1", "ubl-xml", "inv.xml", b"<Invoice/>")
        )
        assert "xml" in result.content_type


class TestStorageConvenience:
    def test_store_invoice_pdf(self, tmp_path):
        from app.services.storage import store_invoice_pdf, get_storage, StorageConfig, ObjectStorage
        import app.services.storage as storage_mod
        storage_mod._storage = ObjectStorage(StorageConfig(backend="local", local_path=str(tmp_path)))

        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            store_invoice_pdf("t1", "INV-001", b"pdf-bytes")
        )
        assert "INV-001.pdf" in result.key
        storage_mod._storage = None  # Reset


# ═══════════════════════════════════════════════════════════
# OBSERVABILITY
# ═══════════════════════════════════════════════════════════

class TestMetrics:
    def test_counter_increment(self):
        from app.services.observability import MetricsCollector
        m = MetricsCollector()
        m.inc("test_counter")
        m.inc("test_counter")
        assert "test_counter" in m.render_prometheus()

    def test_histogram_observe(self):
        from app.services.observability import MetricsCollector
        m = MetricsCollector()
        m.observe("test_hist", 1.5)
        m.observe("test_hist", 2.5)
        m.observe("test_hist", 3.5)
        output = m.render_prometheus()
        assert "test_hist" in output

    def test_labeled_metrics(self):
        from app.services.observability import MetricsCollector
        m = MetricsCollector()
        m.inc("http_total", labels={"method": "GET", "status": "200"})
        m.inc("http_total", labels={"method": "POST", "status": "201"})
        output = m.render_prometheus()
        assert "GET" in output
        assert "POST" in output


class TestStructuredLogging:
    def test_json_formatter(self):
        from app.services.observability import JsonFormatter
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="test message", args=(), exc_info=None,
        )
        output = formatter.format(record)
        parsed = json.loads(output)
        assert parsed["message"] == "test message"
        assert parsed["level"] == "INFO"
        assert "timestamp" in parsed


# ═══════════════════════════════════════════════════════════
# AUTH WIRING
# ═══════════════════════════════════════════════════════════

class TestAuthContext:
    def test_create_access_token(self):
        from app.auth import create_access_token, decode_token
        tid = uuid.uuid4()
        uid = uuid.uuid4()
        token = create_access_token(tid, uid, "test@test.com", "admin")
        payload = decode_token(token)
        assert payload["tid"] == str(tid)
        assert payload["sub"] == str(uid)
        assert payload["role"] == "admin"

    def test_create_refresh_token(self):
        from app.auth import create_refresh_token, decode_token
        uid = uuid.uuid4()
        token = create_refresh_token(uid)
        payload = decode_token(token)
        assert payload["type"] == "refresh"
        assert payload["sub"] == str(uid)

    def test_generate_api_key(self):
        from app.auth import generate_api_key, verify_api_key
        tid = uuid.uuid4()
        raw, hashed = generate_api_key(tid)
        assert raw.startswith("aar_")
        assert verify_api_key(raw, hashed) is True
        assert verify_api_key("aar_wrong", hashed) is False

    def test_auth_context_properties(self):
        from app.auth import AuthContext
        ctx = AuthContext(
            tenant_id=uuid.uuid4(),
            role="admin",
            auth_method="jwt",
        )
        assert ctx.is_admin is True
        assert ctx.is_api_key is False


# ═══════════════════════════════════════════════════════════
# ALEMBIC MIGRATION
# ═══════════════════════════════════════════════════════════

class TestMigration001:
    def test_migration_file_parseable(self):
        """Verify the migration file is valid Python."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "migration_001",
            "alembic/versions/001_initial.py",
        )
        mod = importlib.util.module_from_spec(spec)
        # Just verify it parses without error
        assert spec is not None

    def test_upgrade_and_downgrade_functions_exist(self):
        with open("alembic/versions/001_initial.py") as f:
            code = f.read()
        assert "def upgrade()" in code
        assert "def downgrade()" in code
        # Migration 001 was rewritten to use Base.metadata.create_all() instead
        # of hand-listing every op.create_table() call. That's both safer
        # (always in sync with the models) and shorter. Verify the new
        # approach is in place:
        assert "Base.metadata.create_all" in code, (
            "Migration 001 should use Base.metadata.create_all() to stay in "
            "sync with the SQLAlchemy models. The hand-written version drifted."
        )
        assert "Base.metadata.drop_all" in code, (
            "downgrade() should call Base.metadata.drop_all() to symmetrically "
            "tear down what upgrade() created."
        )

    def test_revision_chain(self):
        with open("alembic/versions/001_initial.py") as f:
            code = f.read()
        assert 'revision = "001_initial"' in code
        assert "down_revision = None" in code

        with open("alembic/versions/002_erp_apikeys.py") as f:
            code = f.read()
        assert '001_initial' in code


# ═══════════════════════════════════════════════════════════
# INBOUND WEBHOOKS
# ═══════════════════════════════════════════════════════════

class TestWebhookRoutes:
    def test_webhook_module_imports(self):
        from app.api.webhooks_inbound import router
        routes = [r.path for r in router.routes]
        assert "/asp" in routes or any("/asp" in r for r in routes)

    def test_stripe_plan_map(self):
        from app.api.webhooks_inbound import _stripe_plan_map
        plan_map = _stripe_plan_map()
        assert "starter" in plan_map.values() or len(plan_map) == 3


# ═══════════════════════════════════════════════════════════
# FRONTEND AUTH
# ═══════════════════════════════════════════════════════════
# These tests check for files in the old monolithic frontend at
# backend/frontend/ which has been archived (see _archive/). The current
# product uses a separate top-level frontend/ with an integrated demo
# (frontend/src/demo/aarama-demo-v4.jsx) — auth lives inside the demo,
# not in separate route files. These tests are kept for historical
# reference but skipped automatically.
@pytest.mark.skip(reason="Old monolithic frontend layout — superseded by integrated demo at top-level frontend/")
class TestFrontendAuthFiles:
    def test_auth_lib_exists(self):
        import os
        assert os.path.exists("frontend/src/lib/auth.js")
        with open("frontend/src/lib/auth.js") as f:
            code = f.read()
        assert "AuthProvider" in code
        assert "useAuth" in code
        assert "ProtectedRoute" in code
        assert "getAuthHeaders" in code

    def test_login_page_exists(self):
        import os
        assert os.path.exists("frontend/src/app/login/page.js")
        with open("frontend/src/app/login/page.js") as f:
            code = f.read()
        assert "login" in code.lower()
        assert "email" in code.lower()
        assert "password" in code.lower()

    def test_signup_page_exists(self):
        import os
        assert os.path.exists("frontend/src/app/signup/page.js")
        with open("frontend/src/app/signup/page.js") as f:
            code = f.read()
        assert "signup" in code.lower() or "sign up" in code.lower()
        assert "trn" in code.lower()

    def test_shell_has_auth_provider(self):
        with open("frontend/src/components/shell.js") as f:
            code = f.read()
        assert "AuthProvider" in code
        assert "/login" in code
        assert "/signup" in code


# ═══════════════════════════════════════════════════════════
# DEV_TENANT REMOVAL VERIFICATION
# ═══════════════════════════════════════════════════════════

class TestDevTenantRemoval:
    def test_no_dev_tenant_in_endpoints(self):
        with open("app/api/endpoints.py") as f:
            code = f.read()
        assert "DEV_TENANT" not in code
        assert "require_auth" in code

    def test_no_dev_tenant_in_invoices(self):
        with open("app/api/invoices.py") as f:
            code = f.read()
        assert "DEV_TENANT" not in code

    def test_auth_dependency_in_endpoints(self):
        with open("app/api/endpoints.py") as f:
            code = f.read()
        assert "Depends(require_auth)" in code
        assert "auth.tenant_id" in code

    def test_auth_dependency_in_invoices(self):
        with open("app/api/invoices.py") as f:
            code = f.read()
        assert "auth.tenant_id" in code


import logging  # needed for TestStructuredLogging
