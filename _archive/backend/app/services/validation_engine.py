"""
PINT AE Validation Engine v1.0
================================
16 validation rules per UAE FTA Ministerial Decision 243/2024:
  - 7 PINT rules (invoice structure per PINT AE standard)
  - 5 FTA rules (UAE Federal Tax Authority requirements)
  - 4 PEPPOL rules (network/transmission requirements)

14-state machine with guarded transitions.
Auto-creates exceptions on CRITICAL failures.
"""
import re
import uuid
from datetime import datetime, date, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ============================================================
# RULE DEFINITIONS
# ============================================================

class RuleCategory(str, Enum):
    PINT = "PINT"
    FTA = "FTA"
    PEPPOL = "PEPPOL"


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    CONDITIONAL = "CONDITIONAL"


@dataclass
class RuleDef:
    """Static definition of a validation rule."""
    rule_id: str
    name: str
    category: RuleCategory
    severity: Severity
    field_path: str
    description: str


# The 16 PINT AE rules — aligned with dashboard v4 RULES array
RULE_REGISTRY: list[RuleDef] = [
    # ── PINT (7 rules) ──
    RuleDef("PINT-001", "Invoice Number", RuleCategory.PINT, Severity.CRITICAL,
            "invoice_number", "Invoice must have a non-empty invoice number (IBT-001)"),
    RuleDef("PINT-002", "Issue Date", RuleCategory.PINT, Severity.CRITICAL,
            "invoice_date", "Invoice must have a valid issue date (IBT-002)"),
    RuleDef("PINT-003", "Type Code", RuleCategory.PINT, Severity.CRITICAL,
            "document_type_code", "Document type must be 380, 381, or 383 (IBT-003)"),
    RuleDef("PINT-005", "Currency Code", RuleCategory.PINT, Severity.CRITICAL,
            "currency_code", "Currency must be a valid ISO 4217 code (IBT-005)"),
    RuleDef("PINT-024", "Spec ID", RuleCategory.PINT, Severity.HIGH,
            "spec_id", "PINT AE specification identifier required (IBT-024)"),
    RuleDef("PINT-006", "Line Items", RuleCategory.PINT, Severity.CRITICAL,
            "lines", "Invoice must have at least one line item (IBG-25)"),
    RuleDef("PINT-007", "Positive Amount", RuleCategory.PINT, Severity.CRITICAL,
            "total_amount", "Invoice total must be non-negative for type 380"),

    # ── FTA (5 rules) ──
    RuleDef("FTA-001", "Seller TRN", RuleCategory.FTA, Severity.CRITICAL,
            "seller_trn", "Seller TRN must be 15 digits starting with 100"),
    RuleDef("FTA-002", "Buyer TRN", RuleCategory.FTA, Severity.CRITICAL,
            "buyer_trn", "Buyer TRN must be 15 digits starting with 100 (if B2B)"),
    RuleDef("FTA-003", "VAT Rate", RuleCategory.FTA, Severity.CRITICAL,
            "lines[].vat_rate", "VAT rate must be 0% or 5% per UAE law"),
    RuleDef("FTA-004", "Arithmetic", RuleCategory.FTA, Severity.CRITICAL,
            "totals", "Line totals must sum to subtotal; subtotal + VAT = total"),
    RuleDef("FTA-005", "Tax Total", RuleCategory.FTA, Severity.CRITICAL,
            "total_vat", "Reported VAT must equal sum of line VAT amounts"),

    # ── PEPPOL (4 rules) ──
    RuleDef("PEP-001", "Signature", RuleCategory.PEPPOL, Severity.CRITICAL,
            "crypto_stamp", "Cryptographic signature required for submission"),
    RuleDef("PEP-002", "UBL Schema", RuleCategory.PEPPOL, Severity.CRITICAL,
            "ubl_xml", "UBL 2.1 XML must be generated before submission"),
    RuleDef("PEP-003", "Exchange Rate", RuleCategory.PEPPOL, Severity.CONDITIONAL,
            "exchange_rate", "Exchange rate required if currency != AED"),
    RuleDef("PEP-004", "HSN/SAC", RuleCategory.PEPPOL, Severity.HIGH,
            "lines[].item_code", "All line items should have HSN/SAC codes"),
]

RULE_MAP: dict[str, RuleDef] = {r.rule_id: r for r in RULE_REGISTRY}

# Valid ISO 4217 currency codes relevant to UAE trade
VALID_CURRENCIES = {"AED", "USD", "EUR", "GBP", "SAR", "BHD", "OMR", "QAR", "KWD", "INR", "CNY", "JPY"}
VALID_DOC_TYPES = {"380", "381", "383"}
TRN_PATTERN = re.compile(r"^100\d{12}$")
FILS = Decimal("0.01")


# ============================================================
# VALIDATION RESULT
# ============================================================

@dataclass
class RuleResult:
    """Result of a single rule check."""
    rule_id: str
    rule_category: str
    passed: bool
    severity: str
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    field_path: Optional[str] = None
    expected_value: Optional[str] = None
    actual_value: Optional[str] = None


@dataclass
class ValidationReport:
    """Complete validation output for one invoice."""
    invoice_id: str
    engine_version: str = "1.0.0"
    validated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    results: list[RuleResult] = field(default_factory=list)
    passed: bool = False
    critical_failures: int = 0
    high_failures: int = 0
    conditional_warnings: int = 0
    total_rules: int = 0

    @property
    def failed_rules(self) -> list[RuleResult]:
        return [r for r in self.results if not r.passed]

    @property
    def next_state(self) -> str:
        """Determine state transition based on results."""
        if self.critical_failures > 0:
            return "EXCEPTION"
        if self.high_failures > 0:
            return "EXCEPTION"
        return "VALIDATED"

    def summary(self) -> dict:
        return {
            "invoice_id": self.invoice_id,
            "passed": self.passed,
            "total_rules": self.total_rules,
            "critical_failures": self.critical_failures,
            "high_failures": self.high_failures,
            "conditional_warnings": self.conditional_warnings,
            "next_state": self.next_state,
            "failed_rules": [r.rule_id for r in self.failed_rules],
        }


# ============================================================
# INVOICE DATA CONTRACT
# ============================================================

@dataclass
class LineData:
    """Normalized line item for validation."""
    line_number: int
    description: str
    item_code: Optional[str]
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal
    vat_category: str
    vat_rate: Decimal
    vat_amount: Decimal
    discount_amount: Decimal = Decimal("0")


@dataclass
class InvoiceData:
    """Normalized invoice for validation. Works with ORM objects or raw dicts."""
    invoice_id: str
    invoice_number: str
    document_type_code: str
    invoice_date: Optional[date]
    currency_code: str
    subtotal: Decimal
    total_vat: Decimal
    total_amount: Decimal
    buyer_name: Optional[str]
    buyer_trn: Optional[str]
    seller_trn: Optional[str]  # from tenant
    lines: list[LineData]
    # Optional fields checked by PEPPOL rules
    ubl_xml: Optional[str] = None
    crypto_stamp: Optional[str] = None
    exchange_rate: Optional[Decimal] = None
    spec_id: str = "urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0"

    @classmethod
    def from_orm(cls, inv, tenant_trn: str = "100234567890003") -> "InvoiceData":
        """Build from SQLAlchemy Invoice model."""
        lines = []
        for l in (inv.lines or []):
            lines.append(LineData(
                line_number=l.line_number,
                description=l.description,
                item_code=l.item_code,
                quantity=l.quantity,
                unit_price=l.unit_price,
                line_total=l.line_total,
                vat_category=l.vat_category,
                vat_rate=l.vat_rate,
                vat_amount=l.vat_amount,
                discount_amount=l.discount_amount or Decimal("0"),
            ))
        return cls(
            invoice_id=str(inv.id),
            invoice_number=inv.invoice_number,
            document_type_code=inv.document_type_code,
            invoice_date=inv.invoice_date,
            currency_code=inv.currency_code,
            subtotal=inv.subtotal,
            total_vat=inv.total_vat,
            total_amount=inv.total_amount,
            buyer_name=inv.buyer_name,
            buyer_trn=inv.buyer_trn,
            seller_trn=tenant_trn,
            lines=lines,
            ubl_xml=inv.ubl_xml,
            crypto_stamp=inv.crypto_stamp,
        )

    @classmethod
    def from_dict(cls, d: dict) -> "InvoiceData":
        """Build from raw dict (for testing / bulk upload)."""
        lines = []
        for i, l in enumerate(d.get("lines", []), 1):
            lines.append(LineData(
                line_number=l.get("line_number", i),
                description=l.get("description", ""),
                item_code=l.get("item_code"),
                quantity=Decimal(str(l.get("quantity", 1))),
                unit_price=Decimal(str(l.get("unit_price", 0))),
                line_total=Decimal(str(l.get("line_total", 0))),
                vat_category=l.get("vat_category", "S"),
                vat_rate=Decimal(str(l.get("vat_rate", 5))),
                vat_amount=Decimal(str(l.get("vat_amount", 0))),
                discount_amount=Decimal(str(l.get("discount_amount", 0))),
            ))
        return cls(
            invoice_id=d.get("invoice_id", str(uuid.uuid4())),
            invoice_number=d.get("invoice_number", ""),
            document_type_code=d.get("document_type_code", "380"),
            invoice_date=d.get("invoice_date"),
            currency_code=d.get("currency_code", "AED"),
            subtotal=Decimal(str(d.get("subtotal", 0))),
            total_vat=Decimal(str(d.get("total_vat", 0))),
            total_amount=Decimal(str(d.get("total_amount", 0))),
            buyer_name=d.get("buyer_name"),
            buyer_trn=d.get("buyer_trn"),
            seller_trn=d.get("seller_trn", "100234567890003"),
            lines=lines,
            ubl_xml=d.get("ubl_xml"),
            crypto_stamp=d.get("crypto_stamp"),
            exchange_rate=Decimal(str(d["exchange_rate"])) if d.get("exchange_rate") else None,
        )


# ============================================================
# RULE IMPLEMENTATIONS
# ============================================================

def _check_pint001(inv: InvoiceData) -> RuleResult:
    """PINT-001: Invoice number must be non-empty, max 94 chars."""
    num = (inv.invoice_number or "").strip()
    ok = 0 < len(num) <= 94
    return RuleResult(
        rule_id="PINT-001", rule_category="PINT", passed=ok, severity="CRITICAL",
        field_path="invoice_number",
        error_code="BR-01" if not ok else None,
        error_message="Invoice number is missing or exceeds 94 characters" if not ok else None,
        actual_value=num[:20] if num else "(empty)",
    )


def _check_pint002(inv: InvoiceData) -> RuleResult:
    """PINT-002: Invoice date must be a valid date."""
    ok = inv.invoice_date is not None
    return RuleResult(
        rule_id="PINT-002", rule_category="PINT", passed=ok, severity="CRITICAL",
        field_path="invoice_date",
        error_code="BR-03" if not ok else None,
        error_message="Invoice date is missing or invalid" if not ok else None,
        actual_value=str(inv.invoice_date) if inv.invoice_date else "(missing)",
    )


def _check_pint003(inv: InvoiceData) -> RuleResult:
    """PINT-003: Document type code must be 380, 381, or 383."""
    ok = inv.document_type_code in VALID_DOC_TYPES
    return RuleResult(
        rule_id="PINT-003", rule_category="PINT", passed=ok, severity="CRITICAL",
        field_path="document_type_code",
        error_code="BR-04" if not ok else None,
        error_message=f"Invalid document type: {inv.document_type_code}. Must be 380/381/383" if not ok else None,
        expected_value="380|381|383",
        actual_value=inv.document_type_code,
    )


def _check_pint005(inv: InvoiceData) -> RuleResult:
    """PINT-005: Currency code must be valid ISO 4217."""
    ok = inv.currency_code in VALID_CURRENCIES
    return RuleResult(
        rule_id="PINT-005", rule_category="PINT", passed=ok, severity="CRITICAL",
        field_path="currency_code",
        error_code="BR-05" if not ok else None,
        error_message=f"Invalid currency: {inv.currency_code}" if not ok else None,
        expected_value="AED|USD|EUR|...",
        actual_value=inv.currency_code,
    )


def _check_pint024(inv: InvoiceData) -> RuleResult:
    """PINT-024: PINT AE specification identifier."""
    ok = inv.spec_id is not None and "peppol" in inv.spec_id.lower()
    return RuleResult(
        rule_id="PINT-024", rule_category="PINT", passed=ok, severity="HIGH",
        field_path="spec_id",
        error_code="BR-AE-01" if not ok else None,
        error_message="Missing PINT AE specification identifier" if not ok else None,
    )


def _check_pint006(inv: InvoiceData) -> RuleResult:
    """PINT-006: At least one line item required."""
    ok = len(inv.lines) >= 1
    return RuleResult(
        rule_id="PINT-006", rule_category="PINT", passed=ok, severity="CRITICAL",
        field_path="lines",
        error_code="BR-16" if not ok else None,
        error_message="Invoice must have at least one line item" if not ok else None,
        actual_value=str(len(inv.lines)),
    )


def _check_pint007(inv: InvoiceData) -> RuleResult:
    """PINT-007: Total amount must be >= 0 for standard invoices (380)."""
    if inv.document_type_code == "381":
        # Credit notes can be negative
        ok = True
    else:
        ok = inv.total_amount >= Decimal("0")
    return RuleResult(
        rule_id="PINT-007", rule_category="PINT", passed=ok, severity="CRITICAL",
        field_path="total_amount",
        error_code="BR-CO-15" if not ok else None,
        error_message=f"Total amount {inv.total_amount} is negative for doc type {inv.document_type_code}" if not ok else None,
        actual_value=str(inv.total_amount),
    )


def _check_fta001(inv: InvoiceData) -> RuleResult:
    """FTA-001: Seller TRN must be 15 digits starting with 100."""
    trn = inv.seller_trn or ""
    ok = bool(TRN_PATTERN.match(trn))
    return RuleResult(
        rule_id="FTA-001", rule_category="FTA", passed=ok, severity="CRITICAL",
        field_path="seller_trn",
        error_code="FTA-TRN-01" if not ok else None,
        error_message=f"Seller TRN '{trn}' invalid. Must be 15 digits starting with 100" if not ok else None,
        expected_value="100XXXXXXXXXXXX",
        actual_value=trn or "(missing)",
    )


def _check_fta002(inv: InvoiceData) -> RuleResult:
    """FTA-002: Buyer TRN must be 15 digits starting with 100 (B2B)."""
    trn = inv.buyer_trn or ""
    # If buyer TRN is provided, it must be valid
    if not trn:
        # B2C scenario — buyer TRN optional
        return RuleResult(
            rule_id="FTA-002", rule_category="FTA", passed=True, severity="CRITICAL",
            field_path="buyer_trn",
        )
    ok = bool(TRN_PATTERN.match(trn))
    return RuleResult(
        rule_id="FTA-002", rule_category="FTA", passed=ok, severity="CRITICAL",
        field_path="buyer_trn",
        error_code="FTA-TRN-02" if not ok else None,
        error_message=f"Buyer TRN '{trn}' invalid. Must be 15 digits starting with 100" if not ok else None,
        expected_value="100XXXXXXXXXXXX",
        actual_value=trn,
    )


def _check_fta003(inv: InvoiceData) -> RuleResult:
    """FTA-003: VAT rate must be 0% or 5% on every line."""
    valid_rates = {Decimal("0"), Decimal("0.00"), Decimal("5"), Decimal("5.00")}
    bad_lines = []
    for l in inv.lines:
        rate_norm = l.vat_rate.quantize(Decimal("0.01"))
        if rate_norm not in {Decimal("0.00"), Decimal("5.00")}:
            bad_lines.append(f"Line {l.line_number}: {l.vat_rate}%")
    ok = len(bad_lines) == 0
    return RuleResult(
        rule_id="FTA-003", rule_category="FTA", passed=ok, severity="CRITICAL",
        field_path="lines[].vat_rate",
        error_code="FTA-VAT-01" if not ok else None,
        error_message=f"Invalid VAT rates: {'; '.join(bad_lines)}" if not ok else None,
        expected_value="0% or 5%",
        actual_value="; ".join(bad_lines) if bad_lines else "OK",
    )


def _check_fta004(inv: InvoiceData) -> RuleResult:
    """FTA-004: Arithmetic check — line totals sum to subtotal; subtotal + VAT = total."""
    errors = []
    # Check line totals sum
    computed_subtotal = Decimal("0")
    for l in inv.lines:
        expected_lt = ((l.quantity * l.unit_price) - l.discount_amount).quantize(FILS, ROUND_HALF_UP)
        if l.line_total != expected_lt:
            errors.append(f"Line {l.line_number}: expected {expected_lt}, got {l.line_total}")
        computed_subtotal += l.line_total

    # Subtotal check (allow 0.01 AED tolerance for rounding across many lines)
    tolerance = FILS * len(inv.lines)
    if abs(computed_subtotal - inv.subtotal) > tolerance:
        errors.append(f"Subtotal: sum of lines={computed_subtotal}, reported={inv.subtotal}")

    # Grand total
    expected_total = (inv.subtotal + inv.total_vat).quantize(FILS, ROUND_HALF_UP)
    if abs(inv.total_amount - expected_total) > FILS:
        errors.append(f"Total: subtotal+VAT={expected_total}, reported={inv.total_amount}")

    ok = len(errors) == 0
    return RuleResult(
        rule_id="FTA-004", rule_category="FTA", passed=ok, severity="CRITICAL",
        field_path="totals",
        error_code="FTA-CALC-01" if not ok else None,
        error_message="; ".join(errors) if errors else None,
    )


def _check_fta005(inv: InvoiceData) -> RuleResult:
    """FTA-005: Tax total must equal sum of line VAT amounts."""
    computed_vat = sum((l.vat_amount for l in inv.lines), Decimal("0"))
    tolerance = FILS * max(len(inv.lines), 1)
    diff = abs(computed_vat - inv.total_vat)
    ok = diff <= tolerance
    return RuleResult(
        rule_id="FTA-005", rule_category="FTA", passed=ok, severity="CRITICAL",
        field_path="total_vat",
        error_code="FTA-TAX-01" if not ok else None,
        error_message=f"VAT total: computed={computed_vat}, reported={inv.total_vat}, diff={diff}" if not ok else None,
        expected_value=str(computed_vat),
        actual_value=str(inv.total_vat),
    )


def _check_pep001(inv: InvoiceData) -> RuleResult:
    """PEP-001: Cryptographic signature required."""
    ok = inv.crypto_stamp is not None and len(inv.crypto_stamp) >= 16
    return RuleResult(
        rule_id="PEP-001", rule_category="PEPPOL", passed=ok, severity="CRITICAL",
        field_path="crypto_stamp",
        error_code="PEP-SIG-01" if not ok else None,
        error_message="Cryptographic signature missing or too short" if not ok else None,
    )


def _check_pep002(inv: InvoiceData) -> RuleResult:
    """PEP-002: UBL 2.1 XML must be generated."""
    ok = inv.ubl_xml is not None and len(inv.ubl_xml) > 100
    return RuleResult(
        rule_id="PEP-002", rule_category="PEPPOL", passed=ok, severity="CRITICAL",
        field_path="ubl_xml",
        error_code="PEP-UBL-01" if not ok else None,
        error_message="UBL 2.1 XML not generated" if not ok else None,
    )


def _check_pep003(inv: InvoiceData) -> RuleResult:
    """PEP-003: Exchange rate required if currency != AED."""
    if inv.currency_code == "AED":
        return RuleResult(
            rule_id="PEP-003", rule_category="PEPPOL", passed=True, severity="CONDITIONAL",
            field_path="exchange_rate",
        )
    ok = inv.exchange_rate is not None and inv.exchange_rate > Decimal("0")
    return RuleResult(
        rule_id="PEP-003", rule_category="PEPPOL", passed=ok, severity="CONDITIONAL",
        field_path="exchange_rate",
        error_code="PEP-FX-01" if not ok else None,
        error_message=f"Exchange rate required for {inv.currency_code}" if not ok else None,
    )


def _check_pep004(inv: InvoiceData) -> RuleResult:
    """PEP-004: All line items should have HSN/SAC codes."""
    missing = [f"Line {l.line_number}" for l in inv.lines if not l.item_code]
    ok = len(missing) == 0
    return RuleResult(
        rule_id="PEP-004", rule_category="PEPPOL", passed=ok, severity="HIGH",
        field_path="lines[].item_code",
        error_code="PEP-HSN-01" if not ok else None,
        error_message=f"Missing HSN/SAC on: {', '.join(missing)}" if not ok else None,
        actual_value=f"{len(missing)} lines missing codes" if missing else "OK",
    )


# Ordered rule checkers
RULE_CHECKERS = [
    _check_pint001, _check_pint002, _check_pint003, _check_pint005,
    _check_pint024, _check_pint006, _check_pint007,
    _check_fta001, _check_fta002, _check_fta003, _check_fta004, _check_fta005,
    _check_pep001, _check_pep002, _check_pep003, _check_pep004,
]


# ============================================================
# VALIDATION ENGINE
# ============================================================

def validate_invoice(inv: InvoiceData, skip_peppol: bool = False) -> ValidationReport:
    """
    Run all 16 PINT AE rules against an invoice.
    
    Args:
        inv: Normalized invoice data
        skip_peppol: If True, skip PEP-001/002 (UBL/signature not yet generated)
    
    Returns:
        ValidationReport with all results and recommended next state
    """
    report = ValidationReport(invoice_id=inv.invoice_id)
    
    for checker in RULE_CHECKERS:
        # Optionally skip PEPPOL submission rules (generated in Session 08/09)
        if skip_peppol and checker.__name__ in ("_check_pep001", "_check_pep002"):
            continue
        
        result = checker(inv)
        report.results.append(result)
        
        if not result.passed:
            if result.severity == "CRITICAL":
                report.critical_failures += 1
            elif result.severity == "HIGH":
                report.high_failures += 1
            elif result.severity == "CONDITIONAL":
                report.conditional_warnings += 1
    
    report.total_rules = len(report.results)
    report.passed = report.critical_failures == 0 and report.high_failures == 0
    
    return report


# ============================================================
# 14-STATE MACHINE
# ============================================================

class InvoiceState(str, Enum):
    RECEIVED = "RECEIVED"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    EXCEPTION = "EXCEPTION"
    READY = "READY"
    SUBMITTED = "SUBMITTED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    APPEALED = "APPEALED"
    CANCELLED = "CANCELLED"
    AMENDED = "AMENDED"
    CREDIT_NOTED = "CREDIT_NOTED"
    ARCHIVED = "ARCHIVED"
    ERROR = "ERROR"


# Allowed transitions: from_state -> {to_state: trigger}
STATE_TRANSITIONS: dict[str, dict[str, str]] = {
    "RECEIVED":     {"VALIDATING": "validation_started", "CANCELLED": "manual_cancel", "ERROR": "system_error"},
    "VALIDATING":   {"VALIDATED": "validation_passed", "EXCEPTION": "validation_failed", "ERROR": "system_error"},
    "VALIDATED":    {"READY": "ubl_generated", "EXCEPTION": "manual_review", "CANCELLED": "manual_cancel"},
    "EXCEPTION":    {"VALIDATING": "revalidate", "CANCELLED": "manual_cancel", "REJECTED": "manual_reject"},
    "READY":        {"SUBMITTED": "asp_submitted", "CANCELLED": "manual_cancel"},
    "SUBMITTED":    {"ACCEPTED": "asp_accepted", "REJECTED": "asp_rejected", "ERROR": "asp_error"},
    "ACCEPTED":     {"ARCHIVED": "auto_archive", "CREDIT_NOTED": "credit_note_issued", "AMENDED": "amendment_issued"},
    "REJECTED":     {"APPEALED": "appeal_submitted", "VALIDATING": "retry_validation", "CANCELLED": "manual_cancel"},
    "APPEALED":     {"ACCEPTED": "appeal_accepted", "REJECTED": "appeal_rejected"},
    "AMENDED":      {"VALIDATING": "amendment_validate"},
    "CREDIT_NOTED": {"ARCHIVED": "auto_archive"},
    "CANCELLED":    {},  # terminal
    "ARCHIVED":     {},  # terminal
    "ERROR":        {"VALIDATING": "error_retry", "CANCELLED": "manual_cancel"},
}

# Terminal states — no further transitions allowed
TERMINAL_STATES = {"CANCELLED", "ARCHIVED"}


def can_transition(from_state: str, to_state: str) -> bool:
    """Check if a state transition is allowed."""
    allowed = STATE_TRANSITIONS.get(from_state, {})
    return to_state in allowed


def get_trigger(from_state: str, to_state: str) -> Optional[str]:
    """Get the trigger label for a transition, or None if disallowed."""
    return STATE_TRANSITIONS.get(from_state, {}).get(to_state)


def get_allowed_transitions(from_state: str) -> list[dict]:
    """List all allowed transitions from a given state."""
    allowed = STATE_TRANSITIONS.get(from_state, {})
    return [{"to_state": ts, "trigger": tr} for ts, tr in allowed.items()]


def is_terminal(state: str) -> bool:
    """Check if a state is terminal (no further transitions)."""
    return state in TERMINAL_STATES


# ============================================================
# ORCHESTRATOR — ties validation + state machine + exceptions
# ============================================================

@dataclass
class ValidationOutcome:
    """Full outcome of validation run — ready for API layer to persist."""
    report: ValidationReport
    new_state: str
    trigger: str
    exceptions_to_create: list[dict] = field(default_factory=list)
    state_transition_allowed: bool = True


def run_validation(inv: InvoiceData, current_state: str, 
                   skip_peppol: bool = True) -> ValidationOutcome:
    """
    Full validation pipeline:
    1. Validate invoice against 16 rules
    2. Determine next state from results
    3. Check state machine allows transition
    4. Build exception records for failures
    
    Args:
        inv: Normalized invoice data
        current_state: Current invoice state
        skip_peppol: Skip UBL/signature checks (default True for pre-submission)
    
    Returns:
        ValidationOutcome with report, new state, and exception records
    """
    # Step 1: Run all rules
    report = validate_invoice(inv, skip_peppol=skip_peppol)
    
    # Step 2: Determine target state
    target_state = report.next_state  # "VALIDATED" or "EXCEPTION"
    
    # Step 3: Check transition is allowed
    # Must go through VALIDATING first
    if current_state != "VALIDATING":
        # Auto-transition to VALIDATING if allowed
        if can_transition(current_state, "VALIDATING"):
            # Will need intermediate transition — caller handles this
            pass
        else:
            return ValidationOutcome(
                report=report,
                new_state=current_state,
                trigger="blocked",
                state_transition_allowed=False,
            )
    
    trigger = get_trigger("VALIDATING", target_state) or "validation_complete"
    
    # Step 4: Build exception records for CRITICAL/HIGH failures
    exceptions = []
    if not report.passed:
        for r in report.failed_rules:
            if r.severity in ("CRITICAL", "HIGH"):
                exceptions.append({
                    "exception_type": r.rule_id,
                    "priority": r.severity,
                    "status": "OPEN",
                    "agent_action": "PENDING",
                    "details": {
                        "rule_id": r.rule_id,
                        "error_code": r.error_code,
                        "error_message": r.error_message,
                        "field_path": r.field_path,
                        "expected": r.expected_value,
                        "actual": r.actual_value,
                    },
                })
    
    return ValidationOutcome(
        report=report,
        new_state=target_state,
        trigger=trigger,
        exceptions_to_create=exceptions,
        state_transition_allowed=True,
    )
