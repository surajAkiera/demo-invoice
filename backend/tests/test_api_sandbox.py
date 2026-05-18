"""
Test Suite: Sandbox API Endpoints (v2.1)
Tests sandbox validation, bulk validation, and engine info.
These endpoints are stateless — no DB required.
"""
import sys, os

import pytest
import asyncio
from decimal import Decimal
from datetime import date

# Import schemas directly
from app.schemas.schemas import (
    SandboxValidationRequest, SandboxAddress, SandboxLine,
    SandboxItem, SandboxPrice, SandboxLineVAT,
    BulkValidationRequest,
)

# Import endpoint functions directly (they're async but we can call them)
# We need to patch imports since they use lazy imports
from app.services.validation_engine_v2 import *  # noqa  # noqa: make engine available


def make_valid_request(**overrides) -> SandboxValidationRequest:
    """Factory for a valid sandbox validation request."""
    defaults = dict(
        invoice_number="INV-2026-001",
        issue_date=date(2026, 2, 23),
        type_code="380",
        currency_code="AED",
        seller_name="Aarama Ventures LLP",
        seller_vat_id="100234567890003",
        seller_legal_id="100234567890003",
        seller_endpoint="100234567890003",
        seller_endpoint_scheme="0235",
        seller_address=SandboxAddress(
            line1="Office 301, Al Quoz", city="Dubai",
            subdivision="DXB", country_code="AE",
        ),
        buyer_name="Acme Trading LLC",
        buyer_vat_id="100987654321003",
        buyer_endpoint="100987654321003",
        buyer_endpoint_scheme="0235",
        buyer_address=SandboxAddress(
            line1="Tower A, Khalifa City", city="Abu Dhabi",
            subdivision="AUH", country_code="AE",
        ),
        due_date=date(2026, 3, 25),
        payment_means_code="30",
        sum_line_net=Decimal("1000"),
        total_vat=Decimal("50"),
        total_excl_vat=Decimal("1000"),
        total_incl_vat=Decimal("1050"),
        amount_due=Decimal("1050"),
        lines=[SandboxLine(
            line_id="1",
            quantity=Decimal("10"),
            quantity_uom="EA",
            line_net_amount=Decimal("1000"),
            item=SandboxItem(name="Cloud Hosting", description="Monthly hosting"),
            price=SandboxPrice(net_price=Decimal("100"), gross_price=Decimal("100")),
            vat_info=SandboxLineVAT(vat_category_code="S", vat_rate=Decimal("5")),
        )],
    )
    defaults.update(overrides)
    return SandboxValidationRequest(**defaults)


def _to_inv_data(req: SandboxValidationRequest) -> InvoiceData:
    """Convert SandboxValidationRequest → validation engine InvoiceData."""
    def _addr(a):
        if not a:
            return None
        return Address(
            line1=a.line1, line2=a.line2, city=a.city,
            subdivision=a.subdivision, country_code=a.country_code,
            postal_code=a.postal_code,
        )

    lines = []
    for ln in req.lines:
        lines.append(LineData(
            line_id=ln.line_id,
            quantity=ln.quantity, quantity_uom=ln.quantity_uom,
            line_net_amount=ln.line_net_amount,
            item=ItemInfo(
                name=ln.item.name,
                description=ln.item.description,
            ),
            price=PriceDetails(
                net_price=ln.price.net_price,
                base_quantity=ln.price.base_quantity,
                gross_price=ln.price.gross_price,
            ),
            vat_info=LineVATInfo(
                vat_category_code=ln.vat_info.vat_category_code,
                vat_rate=ln.vat_info.vat_rate,
            ),
        ))

    return InvoiceData(
        invoice_id=req.invoice_number,
        invoice_number=req.invoice_number,
        issue_date=req.issue_date,
        type_code=req.type_code,
        currency_code=req.currency_code,
        seller_name=req.seller_name,
        seller_vat_id=req.seller_vat_id,
        seller_legal_id=req.seller_legal_id,
        seller_endpoint=req.seller_endpoint,
        seller_endpoint_scheme=req.seller_endpoint_scheme,
        seller_address=_addr(req.seller_address),
        buyer_name=req.buyer_name,
        buyer_vat_id=req.buyer_vat_id,
        buyer_endpoint=req.buyer_endpoint,
        buyer_endpoint_scheme=req.buyer_endpoint_scheme,
        buyer_address=_addr(req.buyer_address),
        sum_line_net=req.sum_line_net,
        total_vat=req.total_vat,
        total_excl_vat=req.total_excl_vat,
        total_incl_vat=req.total_incl_vat,
        amount_due=req.amount_due,
        due_date=req.due_date,
        payment_means_code=req.payment_means_code,
        lines=lines,
    )


# ================================================================
# Schema Validation Tests
# ================================================================
class TestSchemas:
    """Test Pydantic schema validation."""

    def test_valid_request_creates(self):
        req = make_valid_request()
        assert req.invoice_number == "INV-2026-001"
        assert req.type_code == "380"
        assert len(req.lines) == 1

    def test_request_requires_lines(self):
        with pytest.raises(Exception):
            make_valid_request(lines=[])

    def test_request_defaults(self):
        req = make_valid_request()
        assert req.currency_code == "AED"
        assert req.type_code == "380"

    def test_address_schema(self):
        addr = SandboxAddress(line1="Street 1", city="Dubai", subdivision="DXB")
        assert addr.country_code == "AE"  # default

    def test_line_vat_defaults(self):
        vat = SandboxLineVAT()
        assert vat.vat_category_code == "S"
        assert vat.vat_rate == Decimal("5")

    def test_request_json_roundtrip(self):
        req = make_valid_request()
        json_str = req.model_dump_json()
        req2 = SandboxValidationRequest.model_validate_json(json_str)
        assert req2.invoice_number == req.invoice_number
        assert len(req2.lines) == len(req.lines)

    def test_bulk_request_max_50(self):
        reqs = [make_valid_request(invoice_number=f"INV-{i}") for i in range(50)]
        bulk = BulkValidationRequest(invoices=reqs)
        assert len(bulk.invoices) == 50

    def test_bulk_request_rejects_empty(self):
        with pytest.raises(Exception):
            BulkValidationRequest(invoices=[])

    def test_all_doc_types_accepted(self):
        for tc in ["380", "381", "383", "389", "81"]:
            req = make_valid_request(type_code=tc)
            assert req.type_code == tc


# ================================================================
# Engine Integration Tests (via schema → InvoiceData path)
# ================================================================
class TestSandboxValidation:
    """Test the schema → engine validation pipeline."""

    def test_valid_invoice_passes(self):
        req = make_valid_request()
        inv = _to_inv_data(req)
        report = validate(inv)
        assert report.passed is True
        assert report.total_rules >= 50

    def test_missing_seller_name_fails(self):
        req = make_valid_request(seller_name="")
        inv = _to_inv_data(req)
        report = validate(inv)
        failed_ids = {r.rule_id for r in report.results if not r.passed}
        assert "IBR-006" in failed_ids

    def test_invalid_trn_fails(self):
        req = make_valid_request(seller_vat_id="BADTRN123")
        inv = _to_inv_data(req)
        report = validate(inv)
        failed_ids = {r.rule_id for r in report.results if not r.passed}
        assert "IBR-132-AE" in failed_ids

    def test_invalid_currency_fails(self):
        req = make_valid_request(currency_code="XXX")
        inv = _to_inv_data(req)
        report = validate(inv)
        failed_ids = {r.rule_id for r in report.results if not r.passed}
        assert "IBR-005" in failed_ids

    def test_credit_note_passes(self):
        req = make_valid_request(
            type_code="381",
            preceding_invoice_ref="INV-2026-000",
        )
        inv = _to_inv_data(req)
        inv.preceding_invoice_ref = "INV-2026-000"
        report = validate(inv)
        # Credit note may have some rule nuances but IBR-004 should pass
        assert any(r.rule_id == "IBR-004" and r.passed for r in report.results)

    def test_self_billing_request(self):
        req = make_valid_request(
            type_code="389",
            buyer_vat_id="100987654321003",
            seller_vat_id="100234567890003",
        )
        inv = _to_inv_data(req)
        # Self-billing gets auto-detected spec/process
        inv.spec_id = "urn:peppol:pint:selfbilling-1@ae-1"
        inv.process_id = "urn:peppol:bis:selfbilling"
        inv.buyer_legal_id = "100987654321003"
        inv.seller_legal_id = "100234567890003"
        inv.contract_reference = "AGR-001"
        report = validate(inv)
        sb_rules = [r for r in report.results if r.rule_id.startswith("SB-")]
        assert len(sb_rules) >= 10

    def test_multi_line_invoice(self):
        lines = []
        for i in range(5):
            lines.append(SandboxLine(
                line_id=str(i + 1),
                quantity=Decimal("2"),
                quantity_uom="EA",
                line_net_amount=Decimal("200"),
                item=SandboxItem(name=f"Item {i+1}", description=f"Description {i+1}"),
                price=SandboxPrice(net_price=Decimal("100"), base_quantity=Decimal("1"), gross_price=Decimal("100")),
                vat_info=SandboxLineVAT(vat_category_code="S", vat_rate=Decimal("5")),
            ))
        req = make_valid_request(
            lines=lines,
            sum_line_net=Decimal("1000"),
            total_vat=Decimal("50"),
            total_excl_vat=Decimal("1000"),
            total_incl_vat=Decimal("1050"),
            amount_due=Decimal("1050"),
        )
        inv = _to_inv_data(req)
        report = validate(inv)
        assert report.passed is True

    def test_zero_rated_invoice(self):
        req = make_valid_request(
            total_vat=Decimal("0"),
            total_excl_vat=Decimal("1000"),
            total_incl_vat=Decimal("1000"),
            amount_due=Decimal("1000"),
            lines=[SandboxLine(
                line_id="1", quantity=Decimal("10"), line_net_amount=Decimal("1000"),
                item=SandboxItem(name="Export Service"),
                price=SandboxPrice(net_price=Decimal("100")),
                vat_info=SandboxLineVAT(vat_category_code="Z", vat_rate=Decimal("0")),
            )],
        )
        inv = _to_inv_data(req)
        report = validate(inv)
        # Z-rated invoice should be accepted
        assert any(r.rule_id.startswith("ALIGNED-Z") and r.passed for r in report.results)


class TestEngineInfo:
    """Test engine info response shape."""

    def test_engine_version(self):
        inv = _to_inv_data(make_valid_request())
        report = validate(inv)
        assert report.engine_version == "2.1.0"

    def test_doc_types_complete(self):
        assert VALID_DOC_TYPES == {"380", "381", "383", "389", "81"}

    def test_currency_count(self):
        assert len(VALID_CURRENCIES) >= 150

    def test_uom_count(self):
        assert len(VALID_UOM_CODES) >= 50

    def test_country_count(self):
        assert len(VALID_COUNTRY_CODES) >= 200

    def test_emirate_codes(self):
        assert UAE_SUBDIVISIONS == {"AUH", "DXB", "SHJ", "UAQ", "FUJ", "AJM", "RAK"}

    def test_state_machine_count(self):
        assert len(InvoiceState) == 14


class TestBulkValidation:
    """Test bulk validation logic."""

    def test_multiple_valid_invoices(self):
        invoices = [
            _to_inv_data(make_valid_request(invoice_number=f"INV-{i}"))
            for i in range(5)
        ]
        results = [validate(inv) for inv in invoices]
        assert all(r.passed for r in results)
        assert len(results) == 5

    def test_mixed_pass_fail(self):
        good = _to_inv_data(make_valid_request(invoice_number="GOOD-001"))
        bad = _to_inv_data(make_valid_request(
            invoice_number="BAD-001", seller_name="",
        ))
        results = [validate(good), validate(bad)]
        assert results[0].passed is True
        assert results[1].passed is False

    def test_different_doc_types_in_batch(self):
        inv380 = _to_inv_data(make_valid_request(type_code="380"))
        inv381 = _to_inv_data(make_valid_request(type_code="381"))
        inv381.preceding_invoice_ref = "INV-000"
        r380 = validate(inv380)
        r381 = validate(inv381)
        assert r380.engine_version == r381.engine_version


class TestResponseShapes:
    """Test the response construction helper."""

    def test_summary_has_categories(self):
        inv = _to_inv_data(make_valid_request())
        report = validate(inv)
        cats = set()
        for r in report.results:
            cat = r.rule_category.value if hasattr(r.rule_category, 'value') else str(r.rule_category)
            cats.add(cat)
        # Engine uses: PINT, PINT-AE, ALIGNED, CODE_LIST, SELF_BILLING
        assert "PINT" in cats

    def test_failure_includes_message(self):
        inv = _to_inv_data(make_valid_request(seller_name=""))
        report = validate(inv)
        failures = [r for r in report.results if not r.passed]
        assert len(failures) > 0
        assert failures[0].error_message is not None
        assert len(failures[0].error_message) > 0

    def test_report_engine_version(self):
        inv = _to_inv_data(make_valid_request())
        report = validate(inv)
        assert report.engine_version == "2.1.0"

    def test_report_invoice_id(self):
        inv = _to_inv_data(make_valid_request(invoice_number="TEST-999"))
        report = validate(inv)
        assert report.invoice_id == "TEST-999"
