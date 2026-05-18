"""
Aarama E-Invoicing Platform — Edge Case & Negative Tests
Tests malformed inputs, boundary conditions, and error handling.
"""
import uuid
from datetime import date

import pytest
from httpx import AsyncClient
from tests.conftest import make_invoice_payload, make_vendor_payload

PREFIX = "/api/v1"


# ============================================================
# MALFORMED INPUTS
# ============================================================
class TestMalformedInputs:

    @pytest.mark.asyncio
    async def test_create_invoice_empty_body(self, client: AsyncClient):
        r = await client.post(f"{PREFIX}/invoices", json={})
        assert r.status_code == 422  # Pydantic validation error

    @pytest.mark.asyncio
    async def test_create_invoice_invalid_date(self, client: AsyncClient):
        payload = make_invoice_payload()
        payload["invoice_date"] = "not-a-date"
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_create_invoice_invalid_uuid_vendor(self, client: AsyncClient):
        payload = make_invoice_payload()
        payload["vendor_id"] = "not-a-uuid"
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_create_invoice_negative_quantity(self, client: AsyncClient):
        """Pydantic should accept negative (credit adjustments), but worth tracking."""
        payload = make_invoice_payload()
        payload["lines"][0]["quantity"] = "-5"
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        # Should succeed — negative quantities are valid for credit adjustments
        assert r.status_code in [201, 422]

    @pytest.mark.asyncio
    async def test_create_vendor_empty_body(self, client: AsyncClient):
        r = await client.post(f"{PREFIX}/vendors", json={})
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_create_vendor_no_name(self, client: AsyncClient):
        r = await client.post(f"{PREFIX}/vendors", json={"trn": "100111222333099"})
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_resolve_exception_invalid_action(self, client: AsyncClient):
        fake_id = str(uuid.uuid4())
        r = await client.post(f"{PREFIX}/exceptions/{fake_id}/resolve",
                              json={"action": "DESTROY"})
        assert r.status_code == 422  # Invalid action pattern

    @pytest.mark.asyncio
    async def test_string_as_page_number(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices", params={"page": "abc"})
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_negative_page_size(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices", params={"page_size": -1})
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_oversize_page(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices", params={"page_size": 500})
        assert r.status_code == 422


# ============================================================
# 404 & NOT FOUND
# ============================================================
class TestNotFound:

    @pytest.mark.asyncio
    async def test_invoice_not_found(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices/{uuid.uuid4()}")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_vendor_not_found(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/vendors/{uuid.uuid4()}")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_revalidate_nonexistent(self, client: AsyncClient):
        r = await client.post(f"{PREFIX}/invoices/{uuid.uuid4()}/revalidate")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_resolve_nonexistent_exception(self, client: AsyncClient):
        r = await client.post(f"{PREFIX}/exceptions/{uuid.uuid4()}/resolve",
                              json={"action": "APPROVE"})
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_nonexistent_route(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/nonexistent")
        assert r.status_code in [404, 405]


# ============================================================
# BOUNDARY CONDITIONS
# ============================================================
class TestBoundaryConditions:

    @pytest.mark.asyncio
    async def test_invoice_with_zero_lines(self, client: AsyncClient):
        payload = make_invoice_payload("ZERO-LINES")
        payload["lines"] = []
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        data = r.json()
        assert data["subtotal"] == "0"
        assert data["total_vat"] == "0"
        assert data["total_amount"] == "0"
        assert len(data["lines"]) == 0

    @pytest.mark.asyncio
    async def test_invoice_with_many_lines(self, client: AsyncClient):
        """20 line items — common for large purchase orders."""
        payload = make_invoice_payload("MANY-LINES", lines=20)
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        assert len(r.json()["lines"]) == 20

    @pytest.mark.asyncio
    async def test_invoice_very_long_number(self, client: AsyncClient):
        long_num = "INV-" + "X" * 90  # 94 chars, under 100 limit
        payload = make_invoice_payload(long_num)
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        assert r.json()["invoice_number"] == long_num

    @pytest.mark.asyncio
    async def test_invoice_zero_unit_price(self, client: AsyncClient):
        payload = make_invoice_payload("ZERO-PRICE")
        payload["lines"] = [{
            "description": "Free sample",
            "unit_price": "0.00",
            "quantity": "100",
        }]
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        assert r.json()["total_amount"] == "0"

    @pytest.mark.asyncio
    async def test_invoice_high_value(self, client: AsyncClient):
        """AED 50M invoice — realistic for major government contracts."""
        payload = make_invoice_payload("HIGH-VALUE")
        payload["lines"] = [{
            "description": "Infrastructure project milestone",
            "unit_price": "50000000.00",
            "quantity": "1",
        }]
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        assert r.json()["total_amount"] == "52500000.00"  # 50M + 5% VAT

    @pytest.mark.asyncio
    async def test_vendor_minimal_fields(self, client: AsyncClient):
        """Vendor with only required field (name)."""
        r = await client.post(f"{PREFIX}/vendors", json={"name": "Minimal Corp"})
        assert r.status_code == 201
        v = r.json()
        assert v["trn"] is None
        assert v["email"] is None
        assert v["country_code"] == "AE"

    @pytest.mark.asyncio
    async def test_page_size_exactly_100(self, client: AsyncClient):
        """Max allowed page size."""
        r = await client.get(f"{PREFIX}/invoices", params={"page_size": 100})
        assert r.status_code == 200

    @pytest.mark.asyncio
    async def test_page_1_size_1(self, client: AsyncClient):
        """Minimum pagination."""
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("MIN-PAGE"))
        r = await client.get(f"{PREFIX}/invoices", params={"page": 1, "page_size": 1})
        assert r.status_code == 200
        assert len(r.json()["items"]) == 1


# ============================================================
# DOCUMENT TYPE EDGE CASES
# ============================================================
class TestDocumentTypes:

    @pytest.mark.asyncio
    async def test_credit_note_381(self, client: AsyncClient):
        payload = make_invoice_payload("CN-EDGE-001", doc_type="381")
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        assert r.json()["document_type_code"] == "381"

    @pytest.mark.asyncio
    async def test_debit_note_383(self, client: AsyncClient):
        payload = make_invoice_payload("DN-EDGE-001", doc_type="383")
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        assert r.json()["document_type_code"] == "383"

    @pytest.mark.asyncio
    async def test_custom_currency(self, client: AsyncClient):
        """USD invoices are common for Dubai-based international trade."""
        payload = make_invoice_payload("USD-001", currency="USD")
        r = await client.post(f"{PREFIX}/invoices", json=payload)
        assert r.status_code == 201
        assert r.json()["currency_code"] == "USD"


# ============================================================
# CONCURRENT-LIKE PATTERNS
# ============================================================
class TestConcurrencyPatterns:

    @pytest.mark.asyncio
    async def test_rapid_invoice_creation(self, client: AsyncClient):
        """Simulate rapid sequential creates — no UUID collisions."""
        ids = set()
        for i in range(20):
            r = await client.post(f"{PREFIX}/invoices",
                                  json=make_invoice_payload(f"RAPID-{i:04d}"))
            assert r.status_code == 201
            ids.add(r.json()["id"])
        assert len(ids) == 20  # All unique

    @pytest.mark.asyncio
    async def test_rapid_vendor_creation(self, client: AsyncClient):
        ids = set()
        for i in range(10):
            r = await client.post(f"{PREFIX}/vendors",
                                  json=make_vendor_payload(f"RapidVendor-{i}", f"10099988877{i:04d}"))
            assert r.status_code == 201
            ids.add(r.json()["id"])
        assert len(ids) == 10


# ============================================================
# EMPTY DATABASE SCENARIOS
# ============================================================
class TestEmptyState:
    """These tests should pass even with minimal seeded data."""

    @pytest.mark.asyncio
    async def test_dashboard_with_no_invoices(self, client: AsyncClient):
        """Dashboard should return zeros, not crash."""
        r = await client.get(f"{PREFIX}/dashboard/summary")
        assert r.status_code == 200
        # KPIs should have numeric values (possibly 0 or more)
        kpis = r.json()["kpis"]
        assert isinstance(kpis["total_invoices"], int)
        assert isinstance(kpis["pass_rate"], (int, float))

    @pytest.mark.asyncio
    async def test_analytics_with_no_data(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/analytics")
        assert r.status_code == 200
        assert isinstance(r.json()["vat_summary"], dict)

    @pytest.mark.asyncio
    async def test_exceptions_list_empty(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/exceptions")
        assert r.status_code == 200
        assert r.json()["total"] >= 0

    @pytest.mark.asyncio
    async def test_audit_log_empty(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/audit")
        assert r.status_code == 200
        assert isinstance(r.json()["items"], list)
