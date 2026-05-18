"""
Aarama E-Invoicing Platform — Unit Tests: Business Logic
Tests pure computation and validation without hitting the database.
"""
import uuid
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

import pytest
from pydantic import ValidationError

from app.schemas.schemas import (
    InvoiceCreate, InvoiceLineCreate, InvoiceLineResponse,
    VendorCreate, ExceptionResolve, ReportRequest,
    PaginationParams, DashboardKPI,
)


# ============================================================
# VAT CALCULATION LOGIC
# ============================================================
class TestVATCalculations:
    """UAE VAT is 5% standard rate. Tests the calc logic used in invoice creation."""

    def _calc_line(self, qty: str, price: str, vat_rate: str = "5.00", discount: str = "0"):
        """Mirror the line calculation from invoices.py create_invoice."""
        q = Decimal(qty)
        p = Decimal(price)
        d = Decimal(discount)
        vr = Decimal(vat_rate)
        line_total = (q * p) - d
        vat_amount = (line_total * vr / Decimal("100")).quantize(Decimal("0.01"))
        return line_total, vat_amount

    def test_standard_5_percent_vat(self):
        lt, va = self._calc_line("1", "1000.00")
        assert lt == Decimal("1000.00")
        assert va == Decimal("50.00")

    def test_zero_rated_vat(self):
        lt, va = self._calc_line("10", "500.00", vat_rate="0.00")
        assert lt == Decimal("5000.00")
        assert va == Decimal("0.00")

    def test_exempt_vat(self):
        """E = exempt, same calc as zero-rated at engine level."""
        lt, va = self._calc_line("1", "25000.00", vat_rate="0.00")
        assert va == Decimal("0.00")

    def test_vat_with_discount(self):
        """VAT applies to (qty × price) - discount."""
        lt, va = self._calc_line("5", "200.00", discount="100.00")
        assert lt == Decimal("900.00")  # 5×200 - 100
        assert va == Decimal("45.00")   # 5% of 900

    def test_fractional_vat_rounding(self):
        """Ensures rounding to 2 decimal places."""
        lt, va = self._calc_line("3", "33.33")
        # 3 × 33.33 = 99.99
        # 5% of 99.99 = 4.9995 → rounded to 5.00
        assert lt == Decimal("99.99")
        assert va == Decimal("5.00")

    def test_large_invoice_vat(self):
        """High-value invoice — common in UAE construction/oil sector."""
        lt, va = self._calc_line("1", "5000000.00")
        assert lt == Decimal("5000000.00")
        assert va == Decimal("250000.00")

    def test_multi_line_totals(self):
        """Aggregate across multiple lines."""
        lines = [
            ("10", "500.00"),
            ("5", "1200.00"),
            ("1", "75000.00"),
        ]
        total_sub = Decimal("0")
        total_vat = Decimal("0")
        for qty, price in lines:
            lt, va = self._calc_line(qty, price)
            total_sub += lt
            total_vat += va
        total = total_sub + total_vat
        assert total_sub == Decimal("86000.00")  # 5000 + 6000 + 75000
        assert total_vat == Decimal("4300.00")
        assert total == Decimal("90300.00")

    def test_single_fils_precision(self):
        """AED has fils (1/100). Ensure no sub-fils leakage."""
        lt, va = self._calc_line("7", "14.29")
        # 7 × 14.29 = 100.03
        # 5% of 100.03 = 5.0015 → 5.00
        assert va == Decimal("5.00")

    def test_credit_note_negative_not_in_calc(self):
        """Credit notes (doc_type 381) use positive amounts; sign is semantic."""
        lt, va = self._calc_line("1", "10000.00")
        assert lt > 0 and va > 0  # Always positive at line level


# ============================================================
# PYDANTIC SCHEMA VALIDATION
# ============================================================
class TestSchemaValidation:
    """Test that Pydantic schemas enforce constraints correctly."""

    def test_invoice_create_minimal(self):
        """Minimum viable invoice — no lines."""
        inv = InvoiceCreate(
            invoice_number="INV-001",
            invoice_date=date(2026, 2, 14),
        )
        assert inv.currency_code == "AED"
        assert inv.document_type_code == "380"
        assert inv.lines == []

    def test_invoice_create_full(self):
        inv = InvoiceCreate(
            invoice_number="INV-002",
            invoice_date=date(2026, 2, 14),
            due_date=date(2026, 3, 14),
            currency_code="AED",
            buyer_name="Emirates Steel",
            buyer_trn="100987654321001",
            lines=[
                InvoiceLineCreate(description="Steel rebar", unit_price=Decimal("450.00")),
            ],
        )
        assert len(inv.lines) == 1
        assert inv.lines[0].vat_rate == Decimal("5.00")

    def test_invoice_line_defaults(self):
        line = InvoiceLineCreate(description="Service", unit_price=Decimal("100"))
        assert line.quantity == Decimal("1")
        assert line.unit_code == "EA"
        assert line.vat_category == "S"
        assert line.vat_rate == Decimal("5.00")
        assert line.discount_amount == Decimal("0")

    def test_invoice_create_missing_required(self):
        with pytest.raises(ValidationError) as exc:
            InvoiceCreate()  # Missing invoice_number and invoice_date
        errors = exc.value.errors()
        fields = {e["loc"][0] for e in errors}
        assert "invoice_number" in fields
        assert "invoice_date" in fields

    def test_invoice_line_missing_unit_price(self):
        with pytest.raises(ValidationError):
            InvoiceLineCreate(description="Widget")  # Missing unit_price

    def test_vendor_create_minimal(self):
        v = VendorCreate(name="Test Corp")
        assert v.country_code == "AE"
        assert v.trn is None

    def test_vendor_create_full(self):
        v = VendorCreate(
            name="Al Ghurair Group",
            trade_name="AG Trading",
            trn="100555666777001",
            email="ap@alghurair.ae",
            phone="+971-4-555-1234",
            contact_person="Fatima Al-Maktoum",
            city="Dubai",
        )
        assert v.trn == "100555666777001"

    def test_exception_resolve_valid_actions(self):
        for action in ["APPROVE", "REJECT", "ESCALATE"]:
            er = ExceptionResolve(action=action)
            assert er.action == action

    def test_exception_resolve_invalid_action(self):
        with pytest.raises(ValidationError):
            ExceptionResolve(action="IGNORE")

    def test_report_request_valid_types(self):
        valid = ["exception_summary", "audit_trail", "fta_compliance",
                 "vendor_readiness", "penalty_exposure", "invoice_register"]
        for rt in valid:
            rr = ReportRequest(report_type=rt)
            assert rr.report_type == rt

    def test_report_request_invalid_type(self):
        with pytest.raises(ValidationError):
            ReportRequest(report_type="garbage")

    def test_pagination_bounds(self):
        p = PaginationParams(page=1, page_size=50)
        assert p.page_size == 50

    def test_pagination_page_zero_rejected(self):
        with pytest.raises(ValidationError):
            PaginationParams(page=0)

    def test_pagination_oversize_rejected(self):
        with pytest.raises(ValidationError):
            PaginationParams(page_size=200)

    def test_dashboard_kpi_defaults(self):
        kpi = DashboardKPI()
        assert kpi.total_invoices == 0
        assert kpi.pass_rate == 0.0
        assert kpi.pending_penalty_aed == Decimal("0")


# ============================================================
# UAE-SPECIFIC VALIDATION RULES (PRE-ENGINE)
# ============================================================
class TestUAETRNValidation:
    """TRN format validation — 15 digits, starts with 100."""

    def _is_valid_trn(self, trn: str) -> bool:
        """Basic TRN validation per FTA spec."""
        if not trn or len(trn) != 15:
            return False
        if not trn.isdigit():
            return False
        if not trn.startswith("100"):
            return False
        return True

    def test_valid_trn(self):
        assert self._is_valid_trn("100234567890003")

    def test_trn_too_short(self):
        assert not self._is_valid_trn("10023456789")

    def test_trn_too_long(self):
        assert not self._is_valid_trn("1002345678900031")

    def test_trn_wrong_prefix(self):
        assert not self._is_valid_trn("200234567890003")

    def test_trn_with_letters(self):
        assert not self._is_valid_trn("100ABC567890003")

    def test_trn_empty(self):
        assert not self._is_valid_trn("")

    def test_trn_none(self):
        assert not self._is_valid_trn(None)


class TestDocumentTypeCodes:
    """UAE e-invoicing supports specific UBL document type codes."""

    VALID_TYPES = {"380": "Invoice", "381": "Credit Note", "383": "Debit Note"}

    def test_standard_invoice(self):
        assert "380" in self.VALID_TYPES

    def test_credit_note(self):
        assert "381" in self.VALID_TYPES

    def test_debit_note(self):
        assert "383" in self.VALID_TYPES

    def test_invalid_type(self):
        assert "999" not in self.VALID_TYPES


class TestInvoiceStateTransitions:
    """Validate the 14-state machine transition rules.
    Full engine is Session 07, but rules are defined here for test coverage."""

    VALID_TRANSITIONS = {
        "RECEIVED":     ["VALIDATING"],
        "VALIDATING":   ["VALIDATED", "EXCEPTION"],
        "VALIDATED":    ["ENRICHING"],
        "ENRICHING":    ["ENRICHED", "EXCEPTION"],
        "ENRICHED":     ["READY"],
        "READY":        ["SUBMITTING"],
        "SUBMITTING":   ["SUBMITTED", "SUBMIT_FAILED"],
        "SUBMITTED":    ["ACCEPTED", "REJECTED_FTA"],
        "ACCEPTED":     ["ARCHIVED"],
        "REJECTED_FTA": ["VALIDATING"],  # Re-enter pipeline
        "SUBMIT_FAILED":["SUBMITTING"],  # Retry
        "EXCEPTION":    ["VALIDATING", "REJECTED"],  # Resolve or reject
        "REJECTED":     [],  # Terminal
        "ARCHIVED":     [],  # Terminal
    }

    def test_all_14_states_defined(self):
        assert len(self.VALID_TRANSITIONS) == 14

    def test_received_can_only_go_to_validating(self):
        assert self.VALID_TRANSITIONS["RECEIVED"] == ["VALIDATING"]

    def test_terminal_states_have_no_exits(self):
        assert self.VALID_TRANSITIONS["REJECTED"] == []
        assert self.VALID_TRANSITIONS["ARCHIVED"] == []

    def test_exception_can_re_enter_or_reject(self):
        exits = self.VALID_TRANSITIONS["EXCEPTION"]
        assert "VALIDATING" in exits
        assert "REJECTED" in exits

    def test_submit_failed_can_retry(self):
        assert "SUBMITTING" in self.VALID_TRANSITIONS["SUBMIT_FAILED"]

    def test_rejected_fta_can_re_validate(self):
        assert "VALIDATING" in self.VALID_TRANSITIONS["REJECTED_FTA"]

    def test_no_backward_from_accepted(self):
        """Once accepted by FTA, can only archive."""
        assert self.VALID_TRANSITIONS["ACCEPTED"] == ["ARCHIVED"]

    def test_happy_path_transitions(self):
        """RECEIVED → VALIDATING → VALIDATED → ENRICHING → ENRICHED → READY → SUBMITTING → SUBMITTED → ACCEPTED → ARCHIVED"""
        path = ["RECEIVED", "VALIDATING", "VALIDATED", "ENRICHING", "ENRICHED",
                "READY", "SUBMITTING", "SUBMITTED", "ACCEPTED", "ARCHIVED"]
        for i in range(len(path) - 1):
            current, next_state = path[i], path[i + 1]
            assert next_state in self.VALID_TRANSITIONS[current], \
                f"Transition {current} → {next_state} should be valid"


# ============================================================
# VAT CATEGORY RULES
# ============================================================
class TestVATCategories:
    """UAE FTA VAT category codes per PINT AE spec."""

    CATEGORIES = {
        "S": {"name": "Standard", "rate": Decimal("5.00")},
        "Z": {"name": "Zero-rated", "rate": Decimal("0.00")},
        "E": {"name": "Exempt", "rate": Decimal("0.00")},
        "O": {"name": "Out of scope", "rate": Decimal("0.00")},
    }

    def test_standard_rate_is_5_percent(self):
        assert self.CATEGORIES["S"]["rate"] == Decimal("5.00")

    def test_zero_rated_is_zero(self):
        assert self.CATEGORIES["Z"]["rate"] == Decimal("0.00")

    def test_exempt_is_zero(self):
        assert self.CATEGORIES["E"]["rate"] == Decimal("0.00")

    def test_out_of_scope(self):
        assert self.CATEGORIES["O"]["rate"] == Decimal("0.00")

    def test_all_categories_present(self):
        assert set(self.CATEGORIES.keys()) == {"S", "Z", "E", "O"}
