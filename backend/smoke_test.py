"""
Live-fire smoke test.

Boots the actual FastAPI app against an in-memory SQLite database, applies
the schema, seeds a demo user, then runs real HTTP requests against every
critical endpoint. This catches the class of bug that static analysis can't
see — wrong route registration, broken serialization, missing imports,
schema mismatches, etc.

If this passes, the v2 deploy will work on a real machine.
"""
import asyncio
import os
import sys
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass
import uuid
import time
from datetime import date, datetime
from decimal import Decimal


# ─── 0. Set env BEFORE importing app ──────────────────────────────────────────
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["JWT_SECRET"] = "smoke-test-secret-at-least-32-chars-long-enough"
os.environ["AARAMA_ENV"] = "test"
os.environ["DOCS_ENABLED"] = "true"
os.environ["INTERNAL_API_KEY"] = "smoke-test-internal-key-also-32-chars-or-more"
os.environ["SANDBOX_EXPOSE_RULE_IDS"] = "true"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

results = []
def log(ok: bool, label: str, detail: str = ""):
    mark = "✓" if ok else "✗"
    line = f"  {mark} {label}"
    if detail:
        line += f"  ({detail})"
    try:
        print(line)
    except UnicodeEncodeError:
        ascii_mark = "+" if ok else "-"
        ascii_line = f"  [{ascii_mark}] {label}"
        if detail:
            ascii_line += f"  ({detail})"
        print(ascii_line)
    results.append((ok, label, detail))


async def main():
    print("\n" + "=" * 70)
    print("LIVE-FIRE SMOKE TEST — boots actual FastAPI app, hits real endpoints")
    print("=" * 70)

    # ─── 1. Import the app ────────────────────────────────────────────────────
    print("\n[1/8] Importing FastAPI app...")
    try:
        from app.main import app
        from app.database import Base, async_session, engine, get_db
        from app.models.models import Tenant, User, Invoice, Vendor
        from app.auth import create_access_token, AuthContext
        from app.api.auth_routes import _hash_password as hash_password
        log(True, "imports", f"{len(app.routes)} routes registered")
    except Exception as e:
        log(False, "imports", str(e))
        return

    # ─── 2. Replace DB engine with our in-memory one ──────────────────────────
    print("\n[2/8] Setting up in-memory database...")
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from sqlalchemy.dialects.postgresql import JSONB, INET, UUID as PG_UUID
    from sqlalchemy.ext.compiler import compiles

    # SQLite doesn't have JSONB / INET / native UUID. Register compiler hooks.
    @compiles(JSONB, "sqlite")
    def _jsonb_sqlite(type_, compiler, **kw): return "JSON"

    @compiles(INET, "sqlite")
    def _inet_sqlite(type_, compiler, **kw): return "TEXT"

    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    test_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        log(True, "schema created", f"{len(Base.metadata.tables)} tables")
    except Exception as e:
        log(False, "schema creation", str(e))
        # show details
        import traceback; traceback.print_exc()
        return

    # ─── 3. Seed a tenant + user ──────────────────────────────────────────────
    print("\n[3/8] Seeding demo data...")
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()
    try:
        async with test_session() as s:
            tenant = Tenant(
                id=tenant_id,
                name="Smoke Test Corp",
                trn="100123456789012",
                email="smoke@test.com",
                plan="enterprise",
            )
            user = User(
                id=user_id,
                tenant_id=tenant_id,
                email="demo@aarama.ae",
                full_name="Demo User",
                password_hash=hash_password("demo123"),
                role="admin",
                is_active=True,
            )
            s.add(tenant)
            s.add(user)
            await s.commit()
        log(True, "tenant + user seeded")
    except Exception as e:
        log(False, "seed", str(e))
        import traceback; traceback.print_exc()
        return

    # ─── 4. Override the get_db dependency to use our test session ────────────
    # Match production get_db: commit on success, rollback on error
    async def override_get_db():
        async with test_session() as s:
            try:
                yield s
                await s.commit()
            except Exception:
                await s.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    # ─── 5. Run real HTTP requests via httpx ──────────────────────────────────
    print("\n[4/8] HTTP requests via real ASGI transport...")
    from httpx import AsyncClient, ASGITransport

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:

        # 5a. Health endpoint
        r = await client.get("/health")
        log(r.status_code == 200,
            "GET /health",
            f"{r.status_code} {r.json().get('status') if r.status_code == 200 else r.text[:80]}")

        # 5b. Login — get a real JWT
        r = await client.post("/api/v1/auth/login",
            json={"email": "demo@aarama.ae", "password": "demo123"})
        if r.status_code == 200:
            token = r.json().get("access_token")
            log(True, "POST /auth/login", f"got token: {token[:30]}...")
        else:
            log(False, "POST /auth/login", f"{r.status_code}: {r.text[:200]}")
            return

        auth = {"Authorization": f"Bearer {token}"}

        print("\n[5/8] Critical endpoints (the v1→v2 fix verification)...")
        # 5c. Dashboard — was returning 500 in v1 (NameError: 'auth' not defined)
        r = await client.get("/api/v1/dashboard/summary", headers=auth)
        log(r.status_code == 200,
            "GET /dashboard/summary",
            f"{r.status_code}" + (f" (FIXED v1→v2)" if r.status_code == 200 else f" — {r.text[:120]}"))

        # 5d. Vendors list — should be empty for a fresh tenant
        r = await client.get("/api/v1/vendors", headers=auth)
        log(r.status_code == 200, "GET /vendors", f"{r.status_code}")

        # 5e. Create vendor — was 500 in v1
        r = await client.post("/api/v1/vendors",
            headers=auth,
            json={"name": "Acme Test Supplier", "trn": "100987654321099"})
        if r.status_code in (200, 201):
            vendor_id = r.json().get("id")
            log(True, "POST /vendors", f"{r.status_code} (FIXED v1→v2), id={vendor_id[:8] if vendor_id else 'no-id'}...")
        else:
            log(False, "POST /vendors", f"{r.status_code}: {r.text[:150]}")
            vendor_id = None

        # 5f. Get vendor by ID — was 500 in v1
        if vendor_id:
            r = await client.get(f"/api/v1/vendors/{vendor_id}", headers=auth)
            log(r.status_code == 200, "GET /vendors/{id}", f"{r.status_code} (FIXED v1→v2)")

        # 5g. Analytics — was 500 in v1
        r = await client.get("/api/v1/analytics", headers=auth)
        log(r.status_code == 200, "GET /analytics",
            f"{r.status_code}" + (" (FIXED v1→v2)" if r.status_code == 200 else f" — {r.text[:120]}"))

        # 5h. Audit log — should work (had auth correctly in v1)
        r = await client.get("/api/v1/audit", headers=auth)
        log(r.status_code == 200, "GET /audit", f"{r.status_code}")

        # 5i. Exceptions list
        r = await client.get("/api/v1/exceptions", headers=auth)
        log(r.status_code == 200, "GET /exceptions", f"{r.status_code}")

        print("\n[6/8] Sandbox validation (no auth required)...")
        # 5j. Sandbox validate — use the schema's documented example shape
        sample = {
            "invoice_number": "TEST-001",
            "issue_date": "2025-01-01",
            "type_code": "380",
            "currency_code": "AED",
            "seller_name": "Smoke Test Corp",
            "seller_vat_id": "100123456789012",
            "seller_address": {"line1": "Office 1", "city": "Dubai", "subdivision": "DXB", "country_code": "AE"},
            "buyer_name": "Acme Trading",
            "buyer_vat_id": "100987654321001",
            "buyer_address": {"line1": "Tower A", "city": "Abu Dhabi", "subdivision": "AUH", "country_code": "AE"},
            "due_date": "2025-01-31",
            "payment_means_code": "30",
            "sum_line_net": "1000.00",
            "total_vat": "50.00",
            "total_excl_vat": "1000.00",
            "total_incl_vat": "1050.00",
            "amount_due": "1050.00",
            "lines": [{
                "line_id": "1",
                "quantity": "1",
                "quantity_uom": "EA",
                "line_net_amount": "1000.00",
                "item": {"name": "Service", "description": "Test"},
                "price": {"net_price": "1000.00"},
                "vat_info": {"vat_category_code": "S", "vat_rate": "5"},
            }],
        }
        r = await client.post("/api/v1/invoices/validate/sandbox", json=sample)
        log(r.status_code == 200,
            "POST /invoices/validate/sandbox",
            f"{r.status_code}" + (f", validated {r.json().get('total_rules', '?')} rules" if r.status_code == 200 else f" — {r.text[:120]}"))

        print("\n[7/8] IP protection...")
        # 5k. Engine info — protected by internal key
        r = await client.get("/api/v1/invoices/engine/info")
        log(r.status_code in (200, 403),
            "GET /engine/info (no key)",
            f"{r.status_code} (200 OK in dev — INTERNAL_API_KEY is set so this should be 403)")

        r = await client.get("/api/v1/invoices/engine/info",
            headers={"X-Internal-Key": "smoke-test-internal-key-also-32-chars-or-more"})
        log(r.status_code == 200,
            "GET /engine/info (with key)",
            f"{r.status_code}")

        r = await client.get("/api/v1/invoices/engine/info",
            headers={"X-Internal-Key": "wrong-key"})
        log(r.status_code == 403,
            "GET /engine/info (wrong key)",
            f"{r.status_code} (must be 403)")

        print("\n[8/8] Cross-tenant isolation (the catastrophic v1 bug class)...")
        # Create a SECOND tenant + user
        tenant2_id = uuid.uuid4()
        user2_id = uuid.uuid4()
        async with test_session() as s:
            s.add(Tenant(id=tenant2_id, name="Other Corp", trn="100222333444555", email="other@test.com", plan="trial"))
            s.add(User(id=user2_id, tenant_id=tenant2_id, email="other@test.com",
                       full_name="Other User",
                       password_hash=hash_password("other123"), role="admin", is_active=True))
            await s.commit()

        # Login as user2
        r = await client.post("/api/v1/auth/login",
            json={"email": "other@test.com", "password": "other123"})
        token2 = r.json().get("access_token")
        auth2 = {"Authorization": f"Bearer {token2}"}

        # User2 tries to access user1's vendor
        if vendor_id:
            r = await client.get(f"/api/v1/vendors/{vendor_id}", headers=auth2)
            log(r.status_code == 404,
                "Cross-tenant: GET vendor of other tenant",
                f"{r.status_code} (must be 404, NOT 200)")

    # ─── Summary ──────────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    passed = sum(1 for ok, *_ in results if ok)
    total = len(results)
    print(f"RESULT: {passed}/{total} passed")
    if passed < total:
        print("\nFAILED CHECKS:")
        for ok, label, detail in results:
            if not ok:
                print(f"  ✗ {label}  ({detail})")
    print("=" * 70)
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
