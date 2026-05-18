"""
Aarama E-Invoicing Platform — API Test Suite
Project Airborne Session 04
"""
import pytest
from httpx import AsyncClient
from tests.conftest import make_invoice_payload, make_vendor_payload

PREFIX = "/api/v1"


# ============================================================
# HEALTH & ROOT
# ============================================================
class TestHealth:
    @pytest.mark.asyncio
    async def test_root(self, client: AsyncClient):
        r = await client.get("/")
        assert r.status_code == 200
        assert "Aarama" in r.json()["name"]

    @pytest.mark.asyncio
    async def test_health(self, client: AsyncClient):
        r = await client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"


# ============================================================
# INVOICES
# ============================================================
class TestInvoices:
    @pytest.mark.asyncio
    async def test_create_invoice(self, client: AsyncClient):
        payload = make_invoice_payload()
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        data = r.json()
        assert data["invoice_number"] == "TEST-INV-001"
        assert data["state"] == "RECEIVED"
        assert len(data["lines"]) == 2
        assert data["total_amount"] == "105000.00"  # 2 lines × 10 × 5000 × 1.05
        assert len(data["state_history"]) == 1

    @pytest.mark.asyncio
    async def test_create_invoice_vat_calculation(self, client: AsyncClient):
        payload = make_invoice_payload(lines=1)
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        data = r.json()
        assert data["subtotal"] == "50000.00"  # 10 × 5000
        assert data["total_vat"] == "2500.00"   # 5% of 50000
        assert data["total_amount"] == "52500.00"

    @pytest.mark.asyncio
    async def test_list_invoices(self, client: AsyncClient):
        # Create 3 invoices
        for i in range(3):
            await client.post(f"{PREFIX}/invoices", json=make_invoice_payload(f"LIST-{i}"))
        r = await client.get(f"{PREFIX}/invoices")
        assert r.status_code == 200
        data = r.json()
        assert data["total"] >= 3
        assert len(data["items"]) >= 3

    @pytest.mark.asyncio
    async def test_list_invoices_pagination(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices", params={"page": 1, "page_size": 2})
        data = r.json()
        assert len(data["items"]) <= 2
        assert data["page"] == 1
        assert data["page_size"] == 2

    @pytest.mark.asyncio
    async def test_list_invoices_filter_state(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices", params={"state": "RECEIVED"})
        for item in r.json()["items"]:
            assert item["state"] == "RECEIVED"

    @pytest.mark.asyncio
    async def test_list_invoices_search(self, client: AsyncClient):
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("SEARCH-XYZ-789"))
        r = await client.get(f"{PREFIX}/invoices", params={"search": "XYZ"})
        assert any("XYZ" in i["invoice_number"] for i in r.json()["items"])

    @pytest.mark.asyncio
    async def test_get_invoice_detail(self, client: AsyncClient):
        cr = await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("DETAIL-001"))
        inv_id = cr.json()["id"]
        r = await client.get(f"{PREFIX}/invoices/{inv_id}")
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == inv_id
        assert len(data["lines"]) == 2
        assert data["vendor_name"] is None  # No vendor assigned

    @pytest.mark.asyncio
    async def test_get_invoice_not_found(self, client: AsyncClient):
        fake_id = "00000000-0000-0000-0000-000000000000"
        r = await client.get(f"{PREFIX}/invoices/{fake_id}")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_revalidate_invoice(self, client: AsyncClient):
        cr = await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("REVAL-001"))
        inv_id = cr.json()["id"]
        r = await client.post(f"{PREFIX}/invoices/{inv_id}/revalidate")
        assert r.status_code == 200
        assert r.json()["state"] == "VALIDATING"
        assert len(r.json()["state_history"]) == 2  # RECEIVED → VALIDATING

    @pytest.mark.asyncio
    async def test_credit_note(self, client: AsyncClient):
        payload = make_invoice_payload("CN-001", doc_type="381")
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.json()["document_type_code"] == "381"


# ============================================================
# VENDORS
# ============================================================
class TestVendors:
    @pytest.mark.asyncio
    async def test_create_vendor(self, client: AsyncClient):
        r = await client.post(f"{PREFIX}/vendors", json=make_vendor_payload())
        assert r.status_code == 201
        data = r.json()
        assert data["name"] == "Al Futtaim Technologies"
        assert data["trn"] == "100111222333001"
        assert data["performance_score"] == "100.00"

    @pytest.mark.asyncio
    async def test_list_vendors(self, client: AsyncClient):
        await client.post(f"{PREFIX}/vendors", json=make_vendor_payload("V1", "100111222333002"))
        await client.post(f"{PREFIX}/vendors", json=make_vendor_payload("V2", "100111222333003"))
        r = await client.get(f"{PREFIX}/vendors")
        assert r.status_code == 200
        assert r.json()["total"] >= 2

    @pytest.mark.asyncio
    async def test_get_vendor(self, client: AsyncClient):
        cr = await client.post(f"{PREFIX}/vendors", json=make_vendor_payload("GetVendor", "100111222333004"))
        vid = cr.json()["id"]
        r = await client.get(f"{PREFIX}/vendors/{vid}")
        assert r.status_code == 200
        assert r.json()["name"] == "GetVendor"

    @pytest.mark.asyncio
    async def test_vendor_search(self, client: AsyncClient):
        await client.post(f"{PREFIX}/vendors", json=make_vendor_payload("Emirates NBD Finance", "100111222333005"))
        r = await client.get(f"{PREFIX}/vendors", params={"search": "NBD"})
        assert any("NBD" in v["name"] for v in r.json()["items"])


# ============================================================
# DASHBOARD
# ============================================================
class TestDashboard:
    @pytest.mark.asyncio
    async def test_dashboard_summary(self, client: AsyncClient):
        # Ensure at least one invoice exists
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("DASH-001"))
        r = await client.get(f"{PREFIX}/dashboard/summary")
        assert r.status_code == 200
        data = r.json()
        assert "kpis" in data
        assert data["kpis"]["total_invoices"] >= 1
        assert "invoices_by_state" in data
        assert "daily_volume" in data
        assert "top_failed_rules" in data
        assert "recent_activity" in data


# ============================================================
# EXCEPTIONS
# ============================================================
class TestExceptions:
    @pytest.mark.asyncio
    async def test_list_exceptions_empty(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/exceptions")
        assert r.status_code == 200
        assert r.json()["total"] >= 0

    @pytest.mark.asyncio
    async def test_list_exceptions_filter(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/exceptions", params={"status": "OPEN", "priority": "HIGH"})
        assert r.status_code == 200


# ============================================================
# ANALYTICS
# ============================================================
class TestAnalytics:
    @pytest.mark.asyncio
    async def test_analytics(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/analytics")
        assert r.status_code == 200
        data = r.json()
        assert "status_distribution" in data
        assert "top_vendors" in data
        assert "vat_summary" in data


# ============================================================
# AUDIT LOG
# ============================================================
class TestAuditLog:
    @pytest.mark.asyncio
    async def test_list_audit_logs(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/audit")
        assert r.status_code == 200
        assert "items" in r.json()
        assert "total" in r.json()

    @pytest.mark.asyncio
    async def test_audit_filter(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/audit", params={"entity_type": "invoice"})
        assert r.status_code == 200
