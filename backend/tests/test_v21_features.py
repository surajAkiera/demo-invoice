"""
Tests for PINT AE Validation Engine v2.1 — NEW features
Self-billing (389), Code Lists (UNECE/ISO), State Machine, ValidationOutcome
"""
import sys, os, pytest
from datetime import date
from decimal import Decimal

from app.services.validation_engine_v2 import *  # noqa


def make_line(line_id="1", qty=10, price=100, vat_cat="S", vat_rate=5, desc="Widget", uom="EA"):
    return LineData(
        line_id=line_id,
        quantity=Decimal(str(qty)),
        quantity_uom=uom,
        line_net_amount=Decimal(str(qty * price)),
        item=ItemInfo(name=desc, description=desc),
        price=PriceDetails(
            net_price=Decimal(str(price)),
            base_quantity=Decimal("1"),
            gross_price=Decimal(str(price)),
        ),
        vat_info=LineVATInfo(
            vat_category_code=vat_cat,
            vat_rate=Decimal(str(vat_rate)),
        ),
    )


def make_valid_invoice(**overrides):
    defaults = dict(
        invoice_id="TEST-001", invoice_number="INV-2026-001",
        issue_date=date(2026, 2, 23), type_code="380", currency_code="AED",
        due_date=date(2026, 3, 23), payment_means_code="30",
        seller_name="Seller LLC", seller_vat_id="100234567890003",
        seller_legal_id="100234567890003",
        seller_endpoint="100234567890003", seller_endpoint_scheme="0235",
        seller_address=Address(line1="123 Main St", city="Dubai", subdivision="DXB", country_code="AE"),
        buyer_name="Buyer Corp", buyer_vat_id="100987654321003",
        buyer_endpoint="100987654321003", buyer_endpoint_scheme="0235",
        buyer_address=Address(line1="456 Oak Ave", city="Abu Dhabi", subdivision="AUH", country_code="AE"),
        sum_line_net=Decimal("1000"), total_vat=Decimal("50"),
        total_excl_vat=Decimal("1000"), total_incl_vat=Decimal("1050"),
        amount_due=Decimal("1050"),
        lines=[make_line()],
    )
    defaults.update(overrides)
    return InvoiceData(**defaults)


def make_self_billing(**overrides):
    """Create a valid self-billing invoice (type 389)."""
    defaults = dict(
        invoice_id="SB-001", invoice_number="SB-2026-001",
        issue_date=date(2026, 2, 23), type_code="389", currency_code="AED",
        due_date=date(2026, 3, 23), payment_means_code="30",
        spec_id="urn:peppol:pint:selfbilling-1@ae-1",
        process_id="urn:peppol:bis:selfbilling",
        seller_name="Supplier LLC", seller_vat_id="100234567890003",
        seller_legal_id="100234567890003",
        seller_endpoint="100234567890003", seller_endpoint_scheme="0235",
        seller_address=Address(line1="123 Main St", city="Dubai", subdivision="DXB", country_code="AE"),
        buyer_name="Buyer Corp (self-billing)", buyer_vat_id="100987654321003",
        buyer_legal_id="100987654321003",
        buyer_endpoint="100987654321003", buyer_endpoint_scheme="0235",
        buyer_address=Address(line1="456 Oak Ave", city="Abu Dhabi", subdivision="AUH", country_code="AE"),
        buyer_reference="SB-AGREEMENT-001",
        contract_ref="CONTRACT-2026-A",
        sum_line_net=Decimal("1000"), total_vat=Decimal("50"),
        total_excl_vat=Decimal("1000"), total_incl_vat=Decimal("1050"),
        amount_due=Decimal("1050"),
        lines=[make_line()],
    )
    defaults.update(overrides)
    return InvoiceData(**defaults)


# ============================================================
# SELF-BILLING TESTS (Type 389)
# ============================================================

class TestSelfBilling:
    """Tests for self-billing invoice (type 389) rules."""

    def test_valid_self_billing(self):
        inv = make_self_billing()
        report = validate(inv)
        sb_fails = [r for r in report.failed_rules if r.rule_id.startswith("SB-")]
        assert len(sb_fails) == 0, f"Unexpected SB failures: {[(r.rule_id, r.error_message) for r in sb_fails]}"

    def test_sb001_wrong_spec_id(self):
        inv = make_self_billing(spec_id="urn:peppol:pint:billing-1@ae-1")
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-001" in failed_ids

    def test_sb002_wrong_process_id(self):
        inv = make_self_billing(process_id="urn:peppol:bis:billing")
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-002" in failed_ids

    def test_sb003_missing_seller_vat(self):
        inv = make_self_billing(seller_vat_id=None)
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-003" in failed_ids

    def test_sb004_missing_buyer_vat(self):
        inv = make_self_billing(buyer_vat_id=None)
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-004" in failed_ids

    def test_sb005_same_seller_buyer(self):
        inv = make_self_billing(seller_vat_id="100234567890003", buyer_vat_id="100234567890003")
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-005" in failed_ids

    def test_sb006_missing_buyer_reference(self):
        inv = make_self_billing(buyer_reference=None)
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-006" in failed_ids

    def test_sb007_missing_contract_ref_warning(self):
        inv = make_self_billing(contract_ref=None)
        report = validate(inv)
        sb7 = [r for r in report.results if r.rule_id == "SB-007"]
        assert len(sb7) == 1
        assert not sb7[0].passed
        assert sb7[0].severity == "WARNING"

    def test_sb010_missing_seller_legal_id(self):
        inv = make_self_billing(seller_legal_id=None)
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-010" in failed_ids

    def test_sb011_missing_buyer_legal_id(self):
        inv = make_self_billing(buyer_legal_id=None)
        report = validate(inv)
        failed_ids = [r.rule_id for r in report.failed_rules]
        assert "SB-011" in failed_ids

    def test_self_billing_not_triggered_for_380(self):
        """SB rules should NOT run for type 380."""
        inv = make_valid_invoice()
        report = validate(inv)
        sb_rules = [r for r in report.results if r.rule_id.startswith("SB-")]
        assert len(sb_rules) == 0

    def test_type_389_in_valid_doc_types(self):
        assert "389" in VALID_DOC_TYPES


# ============================================================
# CODE LIST VALIDATION TESTS
# ============================================================

class TestCodeLists:
    """Tests for UNECE/ISO code list validation."""

    def test_cl001_valid_uom(self):
        """EA is a valid UNECE Rec.20 code."""
        inv = make_valid_invoice(lines=[make_line(uom="EA")])
        report = validate(inv)
        cl1 = [r for r in report.results if r.rule_id == "CL-001"]
        assert all(r.passed for r in cl1)

    def test_cl001_invalid_uom_warning(self):
        """Unknown UOM should produce a warning."""
        inv = make_valid_invoice(lines=[make_line(uom="BOGUS")])
        report = validate(inv)
        cl1_fail = [r for r in report.results if r.rule_id == "CL-001" and not r.passed]
        assert len(cl1_fail) == 1
        assert cl1_fail[0].severity == "WARNING"

    def test_cl002_valid_payment_means(self):
        inv = make_valid_invoice(payment_means_code="30")
        report = validate(inv)
        cl2 = [r for r in report.results if r.rule_id == "CL-002"]
        assert all(r.passed for r in cl2)

    def test_cl002_invalid_payment_means(self):
        inv = make_valid_invoice(payment_means_code="99")
        report = validate(inv)
        cl2_fail = [r for r in report.results if r.rule_id == "CL-002" and not r.passed]
        assert len(cl2_fail) == 1

    def test_cl004_valid_eas(self):
        inv = make_valid_invoice(seller_endpoint_scheme="0235")
        report = validate(inv)
        cl4 = [r for r in report.results if r.rule_id == "CL-004"]
        assert all(r.passed for r in cl4)

    def test_cl004_invalid_eas(self):
        inv = make_valid_invoice(seller_endpoint_scheme="9999")
        report = validate(inv)
        cl4_fail = [r for r in report.results if r.rule_id == "CL-004" and not r.passed]
        assert len(cl4_fail) == 1

    def test_cl008_valid_country_code(self):
        """AE is valid ISO 3166-1."""
        inv = make_valid_invoice()
        report = validate(inv)
        cl8 = [r for r in report.results if r.rule_id.startswith("CL-008")]
        assert all(r.passed for r in cl8)

    def test_cl008_invalid_country_code(self):
        inv = make_valid_invoice(
            seller_address=Address(line1="x", city="y", subdivision="DXB", country_code="XX"))
        report = validate(inv)
        cl8_fail = [r for r in report.results if r.rule_id == "CL-008a" and not r.passed]
        assert len(cl8_fail) == 1

    def test_comprehensive_currency_list(self):
        """Check that expanded currency list includes common currencies."""
        for code in ["AED", "USD", "EUR", "GBP", "SAR", "BHD", "JPY", "CNY", "INR"]:
            assert code in VALID_CURRENCIES, f"{code} missing from VALID_CURRENCIES"

    def test_uom_list_includes_common_units(self):
        for code in ["EA", "KGM", "LTR", "MTR", "HUR", "KWH", "SET"]:
            assert code in VALID_UOM_CODES, f"{code} missing from VALID_UOM_CODES"


# ============================================================
# STATE MACHINE TESTS
# ============================================================

class TestStateMachine:
    """Tests for the 14-state machine integrated into v2.1."""

    def test_can_transition_received_to_validating(self):
        assert can_transition("RECEIVED", "VALIDATING")

    def test_cannot_transition_received_to_accepted(self):
        assert not can_transition("RECEIVED", "ACCEPTED")

    def test_terminal_states_have_no_exits(self):
        assert can_transition("CANCELLED", "VALIDATING") is False
        assert can_transition("ARCHIVED", "VALIDATING") is False

    def test_is_terminal(self):
        assert is_terminal("CANCELLED")
        assert is_terminal("ARCHIVED")
        assert not is_terminal("RECEIVED")

    def test_get_trigger(self):
        assert get_trigger("RECEIVED", "VALIDATING") == "validation_started"
        assert get_trigger("VALIDATING", "VALIDATED") == "validation_passed"
        assert get_trigger("VALIDATING", "EXCEPTION") == "validation_failed"
        assert get_trigger("RECEIVED", "ACCEPTED") is None

    def test_get_allowed_transitions(self):
        transitions = get_allowed_transitions("RECEIVED")
        states = [t["to_state"] for t in transitions]
        assert "VALIDATING" in states
        assert "CANCELLED" in states
        assert "ACCEPTED" not in states

    def test_exception_can_revalidate(self):
        assert can_transition("EXCEPTION", "VALIDATING")


# ============================================================
# VALIDATION OUTCOME / run_validation TESTS
# ============================================================

class TestValidationOutcome:
    """Tests for run_validation orchestrator."""

    def test_valid_invoice_produces_validated_state(self):
        inv = make_valid_invoice()
        outcome = run_validation(inv)
        assert outcome.report.passed
        assert outcome.new_state == "VALIDATED"
        assert outcome.trigger == "validation_passed"
        assert outcome.state_transition_allowed
        assert len(outcome.exceptions_to_create) == 0

    def test_invalid_invoice_produces_exception_state(self):
        inv = make_valid_invoice(seller_name=None)  # Fails IBR-006
        outcome = run_validation(inv)
        assert not outcome.report.passed
        assert outcome.new_state == "EXCEPTION"
        assert outcome.trigger == "validation_failed"
        assert len(outcome.exceptions_to_create) > 0

    def test_exception_records_have_correct_shape(self):
        inv = make_valid_invoice(invoice_number="")
        outcome = run_validation(inv)
        for exc in outcome.exceptions_to_create:
            assert "exception_type" in exc
            assert "priority" in exc
            assert exc["status"] == "OPEN"
            assert exc["agent_action"] == "PENDING"
            assert "details" in exc

    def test_blocked_from_invalid_state(self):
        inv = make_valid_invoice()
        outcome = run_validation(inv, current_state="CANCELLED")
        assert not outcome.state_transition_allowed
        assert outcome.new_state == "CANCELLED"
        assert outcome.trigger == "blocked"

    def test_backward_compat_critical_failures(self):
        """ValidationReport should expose critical_failures for v1 compat."""
        inv = make_valid_invoice(invoice_number="")
        outcome = run_validation(inv)
        assert outcome.report.critical_failures == outcome.report.fatal_count
        assert outcome.report.high_failures == outcome.report.error_count

    def test_rule_result_compat_aliases(self):
        """RuleResult should have error_code, expected_value, actual_value."""
        inv = make_valid_invoice(currency_code="INVALID")
        outcome = run_validation(inv)
        ibr5 = [r for r in outcome.report.results if r.rule_id == "IBR-005" and not r.passed]
        assert len(ibr5) == 1
        assert ibr5[0].error_code == "IBR-005"
        assert ibr5[0].expected_value is not None
        assert ibr5[0].actual_value == "INVALID"


# ============================================================
# DOC TYPE 389 IN VALID_DOC_TYPES CHECK
# ============================================================

class TestDocTypeValidation:
    def test_type_389_passes_ibr004b(self):
        """Type 389 should pass document type code validation."""
        inv = make_self_billing()
        report = validate(inv)
        ibr4b = [r for r in report.results if r.rule_id == "IBR-004b"]
        assert len(ibr4b) == 1
        assert ibr4b[0].passed

    def test_type_999_fails_ibr004b(self):
        """Invalid type should fail."""
        inv = make_valid_invoice(type_code="999")
        report = validate(inv)
        ibr4b = [r for r in report.results if r.rule_id == "IBR-004b"]
        assert len(ibr4b) == 1
        assert not ibr4b[0].passed


# ============================================================
# TOTAL RULE COUNT CHECK
# ============================================================

class TestRuleCount:
    def test_engine_version(self):
        inv = make_valid_invoice()
        report = validate(inv)
        assert report.engine_version == "2.1.0"

    def test_standard_invoice_rule_count_above_50(self):
        inv = make_valid_invoice()
        report = validate(inv)
        assert report.total_rules >= 50, f"Only {report.total_rules} rules ran"

    def test_self_billing_rule_count_above_60(self):
        inv = make_self_billing()
        report = validate(inv)
        assert report.total_rules >= 60, f"Only {report.total_rules} rules ran"
        # Self-billing should have MORE rules than standard
        inv2 = make_valid_invoice()
        report2 = validate(inv2)
        assert report.total_rules > report2.total_rules, "Self-billing should run more rules"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
