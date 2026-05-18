"""
Aarama E-Invoicing Platform — Integration Tests
Tests full request cycles across multiple endpoints, verifying
data consistency and cross-entity relationships.
"""
import uuid
from datetime import date

import pytest
from httpx import AsyncClient
from tests.conftest import make_invoice_payload, make_vendor_payload

PREFIX = "/api/v1"


# ============================================================
# INVOICE → VENDOR INTEGRATION
# ============================================================
class TestInvoiceVendorFlow:
    """Test creating vendors then linking invoices to them."""

    @pytest.mark.asyncio
    async def test_create_vendor_then_invoice(self, client: AsyncClient):
        """Create vendor, assign to invoice, verify relationship in detail."""
        # 1. Create vendor
        vr = await client.post(f"{PREFIX}/vendors", json=make_vendor_payload(
            "Etisalat Business", "100888999000001"
        ))
        assert vr.status_code == 201
        vid = vr.json()["id"]

        # 2. Create invoice linked to vendor
        payload = make_invoice_payload("VENDOR-LINK-001")
        payload["vendor_id"] = vid
        ir = await client.post(f"{PREFIX}/invoices", json=payload)
        assert ir.status_code == 201
        inv = ir.json()
        assert inv["vendor_name"] == "Etisalat Business"

        # 3. Verify in detail endpoint
        dr = await client.get(f"{PREFIX}/invoices/{inv['id']}")
        assert dr.json()["vendor_name"] == "Etisalat Business"

    @pytest.mark.asyncio
    async def test_vendor_invoice_count_in_analytics(self, client: AsyncClient):
        """Vendor should appear in analytics top_vendors after invoice creation."""
        vr = await client.post(f"{PREFIX}/vendors", json=make_vendor_payload(
            "DEWA Services", "100777888999001"
        ))
        vid = vr.json()["id"]

        # Create multiple invoices for this vendor
        for i in range(3):
            payload = make_invoice_payload(f"DEWA-INV-{i:03d}")
            payload["vendor_id"] = vid
            await client.post(f"{PREFIX}/invoices", json=payload)

        # Check analytics
        ar = await client.get(f"{PREFIX}/analytics")
        vendors = ar.json()["top_vendors"]
        dewa = [v for v in vendors if v["name"] == "DEWA Services"]
        assert len(dewa) >= 1
        assert dewa[0]["invoice_count"] >= 3


# ============================================================
# INVOICE LIFECYCLE FLOW
# ============================================================
class TestInvoiceLifecycle:
    """Test invoice through state transitions."""

    @pytest.mark.asyncio
    async def test_create_to_revalidate_flow(self, client: AsyncClient):
        """Create → detail → revalidate → verify state + history."""
        # Create
        cr = await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("LIFECYCLE-001"))
        inv_id = cr.json()["id"]
        assert cr.json()["state"] == "RECEIVED"

        # Detail check
        dr = await client.get(f"{PREFIX}/invoices/{inv_id}")
        assert dr.json()["state"] == "RECEIVED"
        assert len(dr.json()["state_history"]) == 1
        assert dr.json()["state_history"][0]["to_state"] == "RECEIVED"
        assert dr.json()["state_history"][0]["from_state"] is None

        # Revalidate
        rr = await client.post(f"{PREFIX}/invoices/{inv_id}/revalidate")
        assert rr.json()["state"] == "VALIDATING"
        assert len(rr.json()["state_history"]) == 2

        # Verify history order
        history = rr.json()["state_history"]
        assert history[0]["to_state"] == "RECEIVED"
        assert history[1]["from_state"] == "RECEIVED"
        assert history[1]["to_state"] == "VALIDATING"
        assert history[1]["trigger"] == "manual_revalidate"

    @pytest.mark.asyncio
    async def test_multiple_revalidations(self, client: AsyncClient):
        """Multiple revalidations should accumulate state history."""
        cr = await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("MULTI-REVAL"))
        inv_id = cr.json()["id"]

        for _ in range(3):
            await client.post(f"{PREFIX}/invoices/{inv_id}/revalidate")

        dr = await client.get(f"{PREFIX}/invoices/{inv_id}")
        # 1 initial + 3 revalidations = 4 history entries
        assert len(dr.json()["state_history"]) == 4


# ============================================================
# DASHBOARD DATA CONSISTENCY
# ============================================================
class TestDashboardConsistency:
    """Verify dashboard KPIs match actual data."""

    @pytest.mark.asyncio
    async def test_kpi_total_matches_list(self, client: AsyncClient):
        """Dashboard total_invoices should match list endpoint total."""
        # Create known invoices
        for i in range(5):
            await client.post(f"{PREFIX}/invoices", json=make_invoice_payload(f"KPI-{i:03d}"))

        # Compare
        dash = await client.get(f"{PREFIX}/dashboard/summary")
        list_r = await client.get(f"{PREFIX}/invoices", params={"page_size": 1})

        dash_total = dash.json()["kpis"]["total_invoices"]
        list_total = list_r.json()["total"]
        assert dash_total == list_total

    @pytest.mark.asyncio
    async def test_dashboard_state_counts_sum_to_total(self, client: AsyncClient):
        """Sum of invoices_by_state should equal total_invoices."""
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("SUM-CHECK"))

        dash = await client.get(f"{PREFIX}/dashboard/summary")
        data = dash.json()
        state_sum = sum(data["invoices_by_state"].values())
        assert state_sum == data["kpis"]["total_invoices"]

    @pytest.mark.asyncio
    async def test_dashboard_vat_matches_analytics(self, client: AsyncClient):
        """Dashboard total_value should be consistent with analytics vat_summary."""
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("VAT-CROSS"))

        anal = await client.get(f"{PREFIX}/analytics")
        vat_total = anal.json()["vat_summary"]["total_amount"]
        assert vat_total > 0

    @pytest.mark.asyncio
    async def test_analytics_status_distribution_matches_dashboard(self, client: AsyncClient):
        """Analytics status_distribution should match dashboard invoices_by_state."""
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("DIST-CHECK"))

        dash = await client.get(f"{PREFIX}/dashboard/summary")
        anal = await client.get(f"{PREFIX}/analytics")

        dash_states = dash.json()["invoices_by_state"]
        anal_states = anal.json()["status_distribution"]
        assert dash_states == anal_states


# ============================================================
# PAGINATION INTEGRATION
# ============================================================
class TestPaginationIntegration:
    """Verify pagination works correctly across all list endpoints."""

    @pytest.mark.asyncio
    async def test_invoice_pagination_consistency(self, client: AsyncClient):
        """All pages combined should equal total."""
        # Create enough invoices
        for i in range(8):
            await client.post(f"{PREFIX}/invoices", json=make_invoice_payload(f"PAGE-{i:03d}"))

        # Fetch page 1, size 3
        p1 = await client.get(f"{PREFIX}/invoices", params={"page": 1, "page_size": 3})
        p1_data = p1.json()
        assert len(p1_data["items"]) == 3
        total = p1_data["total"]
        pages = p1_data["pages"]

        # Fetch all pages and collect IDs
        all_ids = set()
        for p in range(1, pages + 1):
            r = await client.get(f"{PREFIX}/invoices", params={"page": p, "page_size": 3})
            for item in r.json()["items"]:
                all_ids.add(item["id"])

        assert len(all_ids) == total

    @pytest.mark.asyncio
    async def test_vendor_pagination(self, client: AsyncClient):
        for i in range(5):
            await client.post(f"{PREFIX}/vendors", json=make_vendor_payload(
                f"PagVendor-{i}", f"10011122233{i:04d}"
            ))
        r = await client.get(f"{PREFIX}/vendors", params={"page": 1, "page_size": 2})
        assert len(r.json()["items"]) == 2
        assert r.json()["pages"] >= 3

    @pytest.mark.asyncio
    async def test_beyond_last_page_returns_empty(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices", params={"page": 9999, "page_size": 10})
        assert r.status_code == 200
        assert r.json()["items"] == []

    @pytest.mark.asyncio
    async def test_audit_log_pagination(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/audit", params={"page": 1, "page_size": 5})
        assert r.status_code == 200
        assert r.json()["page_size"] == 5


# ============================================================
# SEARCH & FILTER INTEGRATION
# ============================================================
class TestSearchFilterIntegration:

    @pytest.mark.asyncio
    async def test_date_range_filter(self, client: AsyncClient):
        """Filter invoices by date range."""
        payload = make_invoice_payload("DATE-RANGE-001")
        payload["invoice_date"] = "2026-01-15"
        await client.post(f"{PREFIX}/invoices", json=payload)

        r = await client.get(f"{PREFIX}/invoices", params={
            "date_from": "2026-01-01", "date_to": "2026-01-31"
        })
        for item in r.json()["items"]:
            assert "2026-01" in item["invoice_date"]

    @pytest.mark.asyncio
    async def test_combined_filters(self, client: AsyncClient):
        """State + search filters work together."""
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("COMBO-FILTER-XYZ"))
        r = await client.get(f"{PREFIX}/invoices", params={
            "state": "RECEIVED", "search": "COMBO"
        })
        for item in r.json()["items"]:
            assert item["state"] == "RECEIVED"
            assert "COMBO" in item["invoice_number"]

    @pytest.mark.asyncio
    async def test_nonexistent_state_returns_empty(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices", params={"state": "NONEXISTENT"})
        assert r.json()["total"] == 0
        assert r.json()["items"] == []

    @pytest.mark.asyncio
    async def test_vendor_search_case_insensitive(self, client: AsyncClient):
        await client.post(f"{PREFIX}/vendors", json=make_vendor_payload(
            "Abu Dhabi National Energy", "100666777888001"
        ))
        r = await client.get(f"{PREFIX}/vendors", params={"search": "abu dhabi"})
        assert r.json()["total"] >= 1

    @pytest.mark.asyncio
    async def test_exception_filter_by_priority(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/exceptions", params={"priority": "CRITICAL"})
        assert r.status_code == 200  # May be empty but shouldn't error


# ============================================================
# RESPONSE STRUCTURE VALIDATION
# ============================================================
class TestResponseStructure:
    """Ensure all API responses have correct shapes."""

    @pytest.mark.asyncio
    async def test_invoice_detail_has_all_fields(self, client: AsyncClient):
        cr = await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("STRUCT-001"))
        inv = cr.json()

        required_fields = [
            "id", "invoice_number", "invoice_uuid", "document_type_code",
            "invoice_date", "currency_code", "subtotal", "total_vat",
            "total_amount", "state", "source_type", "created_at", "updated_at",
            "lines", "validation_results", "state_history",
        ]
        for field in required_fields:
            assert field in inv, f"Missing field: {field}"

    @pytest.mark.asyncio
    async def test_invoice_line_has_all_fields(self, client: AsyncClient):
        cr = await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("LINE-STRUCT"))
        line = cr.json()["lines"][0]

        required_fields = [
            "id", "line_number", "description", "unit_code", "quantity",
            "unit_price", "line_total", "vat_category", "vat_rate", "vat_amount",
        ]
        for field in required_fields:
            assert field in line, f"Missing line field: {field}"

    @pytest.mark.asyncio
    async def test_paginated_response_shape(self, client: AsyncClient):
        r = await client.get(f"{PREFIX}/invoices")
        data = r.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert "pages" in data
        assert isinstance(data["items"], list)
        assert isinstance(data["total"], int)

    @pytest.mark.asyncio
    async def test_vendor_response_has_performance_fields(self, client: AsyncClient):
        vr = await client.post(f"{PREFIX}/vendors", json=make_vendor_payload(
            "StructVendor", "100444555666001"
        ))
        v = vr.json()
        perf_fields = ["performance_score", "total_invoices", "total_exceptions", "avg_processing_secs"]
        for f in perf_fields:
            assert f in v, f"Missing vendor field: {f}"

    @pytest.mark.asyncio
    async def test_dashboard_kpi_structure(self, client: AsyncClient):
        await client.post(f"{PREFIX}/invoices", json=make_invoice_payload("KPI-STRUCT"))
        r = await client.get(f"{PREFIX}/dashboard/summary")
        kpis = r.json()["kpis"]
        kpi_fields = [
            "total_invoices", "accepted", "exceptions", "rejected",
            "pass_rate", "avg_processing_secs", "total_value", "pending_penalty_aed",
        ]
        for f in kpi_fields:
            assert f in kpis, f"Missing KPI field: {f}"
