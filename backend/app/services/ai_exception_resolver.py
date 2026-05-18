"""
AI Exception Resolution Engine v2 — Real LLM Integration
Aarama E-Invoicing Platform · Session 11

Deterministic resolvers handle ~60% of common failures instantly.
Remaining failures go to Groq (default) or Anthropic for AI diagnosis.

Two-phase architecture:
  Phase 1: Pattern-match deterministic fixes (TRN format, arithmetic, missing fields)
  Phase 2: LLM analysis for ambiguous/complex failures (field mapping, context inference)

Standalone module: no FastAPI/SQLAlchemy imports.
All I/O through dataclasses.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from enum import Enum
import json
import logging
import re
from typing import Optional, Callable

logger = logging.getLogger("aarama.ai_resolver")


# ═══════════════════════════════════════════════════════════
# DATA CONTRACTS
# ═══════════════════════════════════════════════════════════

class ResolutionAction(Enum):
    AUTO_FIX = "AUTO_FIX"           # Deterministic fix applied
    AI_SUGGEST = "AI_SUGGEST"       # AI suggested fix, needs human confirm
    ESCALATE = "ESCALATE"           # Too complex, needs human review
    REJECT = "REJECT"               # Cannot be fixed, reject invoice
    NO_ACTION = "NO_ACTION"         # False positive or informational


class Confidence(Enum):
    HIGH = "HIGH"         # >90% — auto-resolve safe
    MEDIUM = "MEDIUM"     # 60-90% — suggest but confirm
    LOW = "LOW"           # <60% — escalate


@dataclass
class FailedRule:
    """A single validation rule that failed."""
    rule_id: str
    rule_name: str
    category: str           # PINT, PINT-AE, ALIGNED, CODELISTS, FTA
    severity: str           # FATAL, ERROR, WARNING, CONDITIONAL
    error_message: str
    field_path: str = ""    # e.g., "buyer_trn", "lines[2].vat_rate"
    expected_value: str = ""
    actual_value: str = ""


@dataclass
class InvoiceContext:
    """Invoice data needed for AI analysis."""
    invoice_id: str
    invoice_number: str
    document_type_code: str
    invoice_date: str
    currency_code: str
    seller_trn: str
    buyer_trn: str
    buyer_name: str
    subtotal: Decimal
    total_vat: Decimal
    total_amount: Decimal
    vat_rate: Decimal = Decimal("5")
    exchange_rate: Optional[Decimal] = None
    seller_name: str = ""
    seller_address: dict = field(default_factory=dict)
    buyer_address: dict = field(default_factory=dict)
    payment_means_code: str = ""
    due_date: str = ""
    lines: list = field(default_factory=list)
    failed_rules: list = field(default_factory=list)


@dataclass
class Resolution:
    """A proposed resolution for a single failed rule."""
    rule_id: str
    action: ResolutionAction
    confidence: Confidence
    diagnosis: str          # Human-readable explanation
    suggested_fix: str      # What should change
    fix_field: str = ""     # Field to modify
    fix_value: str = ""     # New value to set
    reasoning: str = ""     # AI's reasoning chain


@dataclass
class ExceptionAnalysis:
    """Complete AI analysis of an invoice's exceptions."""
    invoice_id: str
    invoice_number: str
    total_failures: int
    auto_fixable: int
    needs_review: int
    resolutions: list       # list of Resolution
    summary: str
    priority: str           # CRITICAL, HIGH, MEDIUM, LOW
    estimated_fix_time: str # "instant", "minutes", "hours", "manual"
    confidence_score: float # 0.0-1.0
    ai_model_used: str = ""
    provider_used: str = ""
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    analyzed_at: str = ""
    deterministic_count: int = 0
    ai_resolved_count: int = 0


# ═══════════════════════════════════════════════════════════
# DETERMINISTIC RESOLVERS (no AI needed)
# Covers ~60% of common failures instantly
# ═══════════════════════════════════════════════════════════

def _check_trn_format(trn: str) -> tuple[bool, str]:
    """Validate UAE TRN format: exactly 15 digits, starts with 1, ends with 03. No separators allowed."""
    if not trn:
        return False, "TRN is empty"
    # Check raw format — PINT-AE requires exactly 15 consecutive digits
    if not trn.isdigit():
        # Check if it's just formatting issues
        cleaned = re.sub(r"[\s\-\.]", "", trn)
        cleaned = re.sub(r"^(TRN|AE|UAE|VAT)[:# ]*", "", cleaned, flags=re.IGNORECASE).strip()
        if cleaned.isdigit() and len(cleaned) == 15:
            return False, f"TRN contains formatting characters (dashes/spaces). Raw: '{trn}'"
        return False, f"TRN contains non-numeric characters"
    if len(trn) != 15:
        return False, f"TRN has {len(trn)} digits, needs 15"
    if not trn.startswith("1"):
        return False, f"TRN starts with '{trn[0]}', must start with '1'"
    if not trn.endswith("03"):
        return False, f"TRN ends with '{trn[-2:]}', must end with '03'"
    return True, "Valid"


def _fix_trn(trn: str) -> Optional[str]:
    """Attempt to fix common TRN issues."""
    if not trn:
        return None
    cleaned = re.sub(r"[\s\-\.]", "", trn)
    cleaned = re.sub(r"^(TRN|AE|UAE|VAT)[:# ]*", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"[^\d]", "", cleaned)
    if len(cleaned) == 15 and cleaned.startswith("1") and cleaned.endswith("03"):
        return cleaned
    if len(cleaned) > 15 and cleaned.startswith("1"):
        candidate = cleaned[:15]
        if candidate.endswith("03"):
            return candidate
    return None


def _check_arithmetic(subtotal: Decimal, vat: Decimal, total: Decimal) -> tuple[bool, str]:
    """Verify subtotal + VAT = total."""
    expected = (subtotal + vat).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    actual = total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if expected == actual:
        return True, "Arithmetic correct"
    diff = abs(expected - actual)
    return False, f"Expected total {expected}, got {actual} (diff: {diff})"


def _fix_arithmetic(subtotal: Decimal, vat: Decimal) -> Decimal:
    return (subtotal + vat).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _check_vat_calculation(subtotal: Decimal, vat: Decimal, rate: Decimal) -> tuple[bool, str]:
    expected = (subtotal * rate / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    actual = vat.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if expected == actual:
        return True, "VAT calculation correct"
    diff = abs(expected - actual)
    return False, f"Expected VAT {expected} ({rate}% of {subtotal}), got {actual} (diff: {diff})"


# Reference data
VALID_SUBDIVISIONS = {"AJM", "AUH", "DXB", "FUJ", "RAK", "SHJ", "UAQ"}
VALID_PAYMENT_MEANS = {
    "1", "10", "20", "30", "31", "42", "48", "49", "50", "51",
    "54", "55", "57", "58", "59", "60", "61", "62", "63", "64",
    "65", "66", "67", "68", "70", "74", "75", "76", "77", "78",
    "91", "92", "93", "94", "95", "96", "97", "ZZZ",
}
EMIRATE_MAP = {
    "DUBAI": "DXB", "ABU DHABI": "AUH", "SHARJAH": "SHJ",
    "AJMAN": "AJM", "FUJAIRAH": "FUJ", "RAS AL KHAIMAH": "RAK",
    "UMM AL QUWAIN": "UAQ",
}
UOM_MAP = {
    "BOXES": "BX", "BOX": "BX", "PCS": "EA", "PIECE": "EA", "PIECES": "EA",
    "EACH": "EA", "KGS": "KGM", "KG": "KGM", "LBS": "LBR", "LB": "LBR",
    "LTR": "LTR", "LITRE": "LTR", "LITER": "LTR", "LTRS": "LTR",
    "MTR": "MTR", "METER": "MTR", "METRE": "MTR", "MTRS": "MTR",
    "HRS": "HUR", "HR": "HUR", "HOUR": "HUR", "HOURS": "HUR",
    "DAYS": "DAY", "SET": "SET", "SETS": "SET", "LOT": "LS",
}


def _resolve_deterministic(ctx: InvoiceContext, rule: FailedRule) -> Optional[Resolution]:
    """
    Try to resolve a failure without AI.
    Covers PINT-AE v2 + legacy FTA rules.
    """

    # ── TRN: Seller (IBR-132-AE / FTA-001) ──
    if rule.rule_id in ("IBR-132-AE", "FTA-001"):
        ok, msg = _check_trn_format(ctx.seller_trn)
        if not ok:
            fixed = _fix_trn(ctx.seller_trn)
            if fixed:
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                    confidence=Confidence.HIGH,
                    diagnosis=f"Seller TRN format error: {msg}",
                    suggested_fix=f"Cleaned TRN: {fixed}",
                    fix_field="seller_trn", fix_value=fixed,
                    reasoning="Removed formatting characters and validated 15-digit PINT-AE pattern.",
                )
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis=f"Seller TRN invalid: {msg}",
                suggested_fix="Contact seller to provide correct TRN",
                reasoning="TRN cannot be deterministically corrected from available data.",
            )

    # ── TRN: Buyer (IBR-133-AE / FTA-002) ──
    if rule.rule_id in ("IBR-133-AE", "FTA-002"):
        ok, msg = _check_trn_format(ctx.buyer_trn)
        if not ok:
            fixed = _fix_trn(ctx.buyer_trn)
            if fixed:
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                    confidence=Confidence.HIGH,
                    diagnosis=f"Buyer TRN format error: {msg}",
                    suggested_fix=f"Cleaned TRN: {fixed}",
                    fix_field="buyer_trn", fix_value=fixed,
                    reasoning="Removed formatting characters and validated 15-digit PINT-AE pattern.",
                )
            cleaned = re.sub(r"[^\d]", "", ctx.buyer_trn)
            if len(cleaned) == 15 and not cleaned.startswith("1"):
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                    confidence=Confidence.MEDIUM,
                    diagnosis=f"Buyer TRN doesn't start with '1': {cleaned[:3]}...",
                    suggested_fix="Verify TRN with buyer — possible transposition error",
                    reasoning="TRN has correct length but wrong prefix. Likely data entry error.",
                )
            # TRN cannot be auto-corrected
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis=f"Buyer TRN invalid: {msg}",
                suggested_fix="Contact buyer to provide correct TRN",
                reasoning="TRN cannot be deterministically corrected from available data.",
            )

    # ── Seller Address (IBR-143-AE) ──
    if rule.rule_id == "IBR-143-AE":
        addr = ctx.seller_address
        missing = []
        if not addr.get("line1"):
            missing.append("street (line1)")
        if not addr.get("city"):
            missing.append("city")
        if not addr.get("subdivision"):
            missing.append("subdivision (emirate code)")
        if not addr.get("country_code"):
            missing.append("country_code")

        # Check subdivision validity even if present
        sub = addr.get("subdivision", "")
        sub_fix = None
        if sub:
            if sub.upper() in VALID_SUBDIVISIONS:
                sub_fix = sub.upper() if sub != sub.upper() else None  # Only fix case issues
            else:
                sub_fix = EMIRATE_MAP.get(sub.upper())
                if not sub_fix:
                    # Subdivision present but unrecognized
                    if not missing:
                        missing.append(f"subdivision '{sub}' not a valid emirate code")

        if sub_fix and (not missing or (len(missing) == 1 and "subdivision" in missing[0])):
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                confidence=Confidence.HIGH,
                diagnosis=f"Seller subdivision '{sub}' needs PINT-AE code format",
                suggested_fix=f"Normalize subdivision to '{sub_fix}'",
                fix_field="seller_address.subdivision", fix_value=sub_fix,
                reasoning=f"Mapped '{sub}' to UAE emirate code '{sub_fix}' per ISO 3166-2:AE.",
            )
        if missing:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                confidence=Confidence.MEDIUM,
                diagnosis=f"Seller address incomplete: {', '.join(missing)}",
                suggested_fix="Complete seller address with all required fields",
                reasoning="PINT-AE requires seller address with street, city, emirate subdivision, and country code.",
            )

    # ── Arithmetic (CALC-TOTAL-INCL / FTA-004) ──
    if rule.rule_id in ("CALC-TOTAL-INCL", "FTA-004", "ALIGNED-IBRP-CALC-01"):
        ok, msg = _check_arithmetic(ctx.subtotal, ctx.total_vat, ctx.total_amount)
        if not ok:
            correct_total = _fix_arithmetic(ctx.subtotal, ctx.total_vat)
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                confidence=Confidence.HIGH,
                diagnosis=msg,
                suggested_fix=f"Recalculated total: {correct_total}",
                fix_field="total_amount", fix_value=str(correct_total),
                reasoning=f"subtotal ({ctx.subtotal}) + VAT ({ctx.total_vat}) = {correct_total}. Rounding corrected.",
            )

    # ── Tax Total (CALC-TAX-TOTAL / FTA-005) ──
    if rule.rule_id in ("CALC-TAX-TOTAL", "FTA-005", "ALIGNED-IBRP-CALC-02"):
        ok, msg = _check_vat_calculation(ctx.subtotal, ctx.total_vat, ctx.vat_rate)
        if not ok:
            expected_vat = (ctx.subtotal * ctx.vat_rate / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                confidence=Confidence.HIGH,
                diagnosis=msg,
                suggested_fix=f"Recalculated VAT: {expected_vat}",
                fix_field="total_vat", fix_value=str(expected_vat),
                reasoning=f"{ctx.subtotal} × {ctx.vat_rate}% = {expected_vat}",
            )

    # ── Payment Means (IBR-049) ──
    if rule.rule_id == "IBR-049":
        pmc = ctx.payment_means_code
        if not pmc:
            if ctx.document_type_code == "381":
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                    confidence=Confidence.HIGH,
                    diagnosis="Credit notes do not require payment means code",
                    suggested_fix="Set payment_means_code to '1' for credit notes",
                    fix_field="payment_means_code", fix_value="1",
                    reasoning="PINT-AE: credit note type 381 uses payment means '1' by convention.",
                )
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                confidence=Confidence.MEDIUM,
                diagnosis="Payment means code is required but missing",
                suggested_fix="Set to '30' (bank transfer) or appropriate code",
                fix_field="payment_means_code", fix_value="30",
                reasoning="Most common UAE payment means is bank transfer (30). Confirm with issuer.",
            )

    # ── Due Date (IBR-127-AE) ──
    if rule.rule_id == "IBR-127-AE":
        if not ctx.due_date:
            try:
                from datetime import datetime as dt, timedelta
                inv_date = dt.strptime(ctx.invoice_date, "%Y-%m-%d")
                due = (inv_date + timedelta(days=30)).strftime("%Y-%m-%d")
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                    confidence=Confidence.MEDIUM,
                    diagnosis="Due date is required but missing",
                    suggested_fix=f"Set due_date to {due} (30 days from invoice date)",
                    fix_field="due_date", fix_value=due,
                    reasoning="PINT-AE requires due date. Defaulting to net 30; confirm with issuer.",
                )
            except (ValueError, TypeError):
                pass

    # ── Invoice Number (PINT-001 / IBR-001) ──
    if rule.rule_id in ("PINT-001", "IBR-001"):
        return Resolution(
            rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
            confidence=Confidence.LOW,
            diagnosis="Invoice number is empty or exceeds 94 characters",
            suggested_fix="Provide a valid invoice number",
            reasoning="Invoice number must be provided by the issuer. Cannot be auto-generated.",
        )

    # ── Document Type (PINT-003 / IBR-004) ──
    if rule.rule_id in ("PINT-003", "IBR-004"):
        if ctx.document_type_code not in ("380", "381", "383", "389"):
            if ctx.total_amount < 0:
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                    confidence=Confidence.MEDIUM,
                    diagnosis=f"Invalid type code '{ctx.document_type_code}'. Negative amount suggests credit note.",
                    suggested_fix="Change document_type_code to 381 (Credit Note)",
                    fix_field="document_type_code", fix_value="381",
                    reasoning="Negative total typically indicates a credit note (381).",
                )
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                confidence=Confidence.MEDIUM,
                diagnosis=f"Invalid type code '{ctx.document_type_code}'. Valid: 380/381/383/389.",
                suggested_fix="Change to 380 (standard invoice)",
                fix_field="document_type_code", fix_value="380",
                reasoning="Defaulting to 380 (Invoice).",
            )

    # ── Exchange Rate (PEP-003) ──
    if rule.rule_id in ("PEP-003", "IBR-CURRENCY"):
        if ctx.currency_code != "AED" and not ctx.exchange_rate:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                confidence=Confidence.MEDIUM,
                diagnosis=f"Currency is {ctx.currency_code} but no exchange rate to AED",
                suggested_fix="Add exchange rate to AED",
                fix_field="exchange_rate",
                reasoning="PINT-AE requires exchange rate for non-AED currencies.",
            )

    # ── VAT Rate (FTA-003) ──
    if rule.rule_id in ("FTA-003", "IBR-VAT-CAT"):
        return Resolution(
            rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
            confidence=Confidence.MEDIUM,
            diagnosis=f"Invalid VAT rate or category: {rule.actual_value}. "
                      f"UAE permits S (5%), Z (0%), E (exempt), AE (reverse charge), O (not subject), K (intra-GCC).",
            suggested_fix="Set correct VAT rate/category",
            fix_field="vat_rate",
            reasoning="UAE VAT law per Federal Decree-Law No. 8/2017 as amended.",
        )

    # ── Code List: UOM (CL-xxx) ──
    if rule.rule_id.startswith("CL-"):
        if "UOM" in rule.error_message or "Rec.20" in rule.error_message:
            actual = rule.actual_value.upper() if rule.actual_value else ""
            mapped = UOM_MAP.get(actual)
            if mapped:
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                    confidence=Confidence.HIGH,
                    diagnosis=f"UOM code '{rule.actual_value}' not in UNECE Rec.20",
                    suggested_fix=f"Map '{rule.actual_value}' → '{mapped}'",
                    fix_field=rule.field_path or "quantity_uom", fix_value=mapped,
                    reasoning=f"Common UOM '{actual}' maps to UNECE Rec.20 code '{mapped}'.",
                )

    # ── Missing Seller Name (IBR-006 / PINT-S-002) ──
    if rule.rule_id in ("IBR-006", "PINT-S-002"):
        if not ctx.seller_name:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis="Seller name is required but missing",
                suggested_fix="Provide seller legal name",
                reasoning="PINT-AE IBR-006: seller name is mandatory. Must come from issuer.",
            )

    # ── Missing Buyer Name (IBR-007) ──
    if rule.rule_id == "IBR-007":
        if not ctx.buyer_name:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis="Buyer name is required but missing",
                suggested_fix="Provide buyer legal name",
                reasoning="PINT-AE IBR-007: buyer name is mandatory. Must come from buyer.",
            )

    # ── Missing Country Code (IBR-008 seller / IBR-010 buyer) ──
    if rule.rule_id in ("IBR-008", "IBR-010"):
        which = "Seller" if rule.rule_id == "IBR-008" else "Buyer"
        addr = ctx.seller_address if rule.rule_id == "IBR-008" else ctx.buyer_address
        cc = addr.get("country_code", "")
        if not cc:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                confidence=Confidence.HIGH,
                diagnosis=f"{which} country code missing",
                suggested_fix=f"Set {which.lower()}_address.country_code to 'AE'",
                fix_field=f"{which.lower()}_address.country_code", fix_value="AE",
                reasoning=f"UAE e-invoicing: defaulting {which.lower()} country to AE.",
            )
        if len(cc) != 2:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis=f"{which} country code '{cc}' is not a valid ISO 3166-1 alpha-2 code",
                suggested_fix="Provide valid 2-letter country code",
                reasoning="PINT-AE requires ISO 3166-1 alpha-2 country codes.",
            )

    # ── Date Format (IBR-073) ──
    if rule.rule_id == "IBR-073":
        inv_date = ctx.invoice_date
        if inv_date:
            for fmt_in, fmt_out in [
                (r"(\d{2})/(\d{2})/(\d{4})", r"\3-\2-\1"),   # DD/MM/YYYY → YYYY-MM-DD
                (r"(\d{2})-(\d{2})-(\d{4})", r"\3-\2-\1"),   # DD-MM-YYYY → YYYY-MM-DD
                (r"(\d{2})\.(\d{2})\.(\d{4})", r"\3-\2-\1"),  # DD.MM.YYYY → YYYY-MM-DD
            ]:
                m = re.match(fmt_in, inv_date)
                if m:
                    fixed = re.sub(fmt_in, fmt_out, inv_date)
                    return Resolution(
                        rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                        confidence=Confidence.HIGH,
                        diagnosis=f"Invoice date '{inv_date}' not in YYYY-MM-DD format",
                        suggested_fix=f"Reformatted to {fixed}",
                        fix_field="invoice_date", fix_value=fixed,
                        reasoning=f"PINT-AE requires ISO 8601 date format (YYYY-MM-DD).",
                    )

    # ── Electronic Address (IBR-080 / IBR-081) ──
    if rule.rule_id in ("IBR-080", "IBR-081"):
        which = "Seller" if rule.rule_id == "IBR-080" else "Buyer"
        trn = ctx.seller_trn if rule.rule_id == "IBR-080" else ctx.buyer_trn
        if trn and len(trn) == 15:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                confidence=Confidence.HIGH,
                diagnosis=f"{which} electronic address (endpoint ID) is missing",
                suggested_fix=f"Use TRN {trn} as endpoint ID with scheme 0235",
                fix_field=f"{which.lower()}_endpoint_id", fix_value=trn,
                reasoning=f"PINT-AE: TRN used as Peppol endpoint identifier (scheme 0235).",
            )

    # ── Buyer TRN (IBR-132-AE-B) ──
    if rule.rule_id == "IBR-132-AE-B":
        ok, msg = _check_trn_format(ctx.buyer_trn)
        if not ok:
            fixed = _fix_trn(ctx.buyer_trn)
            if fixed:
                return Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                    confidence=Confidence.HIGH,
                    diagnosis=f"Buyer TRN format error: {msg}",
                    suggested_fix=f"Cleaned TRN: {fixed}",
                    fix_field="buyer_trn", fix_value=fixed,
                    reasoning="Removed formatting characters and validated 15-digit pattern.",
                )

    # ── Buyer Address (IBR-144-AE) ──
    if rule.rule_id == "IBR-144-AE":
        addr = ctx.buyer_address
        missing = []
        if not addr.get("city"):
            missing.append("city")
        if not addr.get("country_code"):
            missing.append("country_code")
        sub = addr.get("subdivision", "")
        sub_fix = EMIRATE_MAP.get(sub.upper()) if sub else None
        if sub_fix:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                confidence=Confidence.HIGH,
                diagnosis=f"Buyer subdivision '{sub}' needs PINT-AE code format",
                suggested_fix=f"Normalize to '{sub_fix}'",
                fix_field="buyer_address.subdivision", fix_value=sub_fix,
                reasoning=f"Mapped '{sub}' to emirate code '{sub_fix}' per ISO 3166-2:AE.",
            )
        if missing:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                confidence=Confidence.MEDIUM,
                diagnosis=f"Buyer address incomplete: {', '.join(missing)}",
                suggested_fix="Complete buyer address",
                reasoning="PINT-AE: buyer address needs city + country at minimum.",
            )

    # ── Line Amount Calculation (IBR-147-AE / ALIGNED-IBRP-CALC-04) ──
    if rule.rule_id in ("IBR-147-AE", "ALIGNED-IBRP-CALC-04"):
        for i, ln in enumerate(ctx.lines):
            try:
                qty = Decimal(str(ln.get("quantity", 1)))
                price = Decimal(str(ln.get("unit_price", 0)))
                expected = (qty * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                actual = Decimal(str(ln.get("line_net_amount", 0)))
                if actual != expected:
                    return Resolution(
                        rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                        confidence=Confidence.HIGH,
                        diagnosis=f"Line {i+1}: qty({qty}) × price({price}) = {expected}, got {actual}",
                        suggested_fix=f"Correct line {i+1} net amount to {expected}",
                        fix_field=f"lines[{i}].line_net_amount", fix_value=str(expected),
                        reasoning=f"Recalculated line extension: {qty} × {price} = {expected}.",
                    )
            except (InvalidOperation, ValueError, KeyError):
                continue

    # ── Legal Registration (IBR-150-AE) ──
    if rule.rule_id == "IBR-150-AE":
        if ctx.seller_trn and len(ctx.seller_trn) == 15:
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AUTO_FIX,
                confidence=Confidence.HIGH,
                diagnosis="Seller legal registration (company ID) is missing",
                suggested_fix=f"Use TRN {ctx.seller_trn} as legal registration with scheme 0235",
                fix_field="seller_legal_registration", fix_value=ctx.seller_trn,
                reasoning="PINT-AE: TRN serves as legal registration identifier in UAE.",
            )

    # ── ALIGNED VAT Rules (ALIGNED-S-05, ALIGNED-S-06) ──
    if rule.rule_id in ("ALIGNED-S-05", "ALIGNED-S-06"):
        return Resolution(
            rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
            confidence=Confidence.MEDIUM,
            diagnosis=f"VAT category/rate inconsistency: {rule.error_message}",
            suggested_fix="Verify VAT category matches the rate (S=5%, Z=0%, E=exempt)",
            fix_field="vat_category",
            reasoning="UAE Federal Decree-Law No. 8/2017: standard rate is 5% (category S).",
        )

    # ── Self-billing rules (SB-001 to SB-011) ──
    if rule.rule_id.startswith("SB-"):
        if ctx.document_type_code != "389":
            return Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.AI_SUGGEST,
                confidence=Confidence.MEDIUM,
                diagnosis=f"Self-billing rule {rule.rule_id} failed on doc type {ctx.document_type_code}",
                suggested_fix="Change document_type_code to 389 for self-billing invoices",
                fix_field="document_type_code", fix_value="389",
                reasoning="Self-billing rules only apply to document type 389.",
            )

    return None  # No deterministic resolution — escalate to AI


# ═══════════════════════════════════════════════════════════
# AI SYSTEM PROMPT (PINT-AE v2 aware)
# ═══════════════════════════════════════════════════════════

AI_SYSTEM_PROMPT = """You are an e-invoicing compliance expert for the UAE Federal Tax Authority (FTA).
You analyze validation failures on invoices submitted under Ministerial Decision 243/2024 (PINT-AE standard, OpenPeppol).

Given an invoice's data and specific validation failures, provide:
1. Root cause diagnosis for each failure
2. Specific fix recommendation with exact field names and values
3. Confidence level (HIGH/MEDIUM/LOW)
4. Whether it can be auto-fixed or needs human review

CRITICAL: Respond ONLY with valid JSON. No markdown, no explanation outside JSON.

{
  "resolutions": [
    {
      "rule_id": "IBR-132-AE",
      "diagnosis": "Seller TRN has dashes that violate 15-digit format",
      "suggested_fix": "Remove dashes: change to 100234567890003",
      "fix_field": "seller_trn",
      "fix_value": "100234567890003",
      "confidence": "HIGH",
      "action": "AUTO_FIX",
      "reasoning": "TRN 100-234-567-890-003 contains formatting dashes. PINT-AE requires raw 15-digit format."
    }
  ]
}

Valid actions: AUTO_FIX (high confidence), AI_SUGGEST (needs confirm), ESCALATE (complex), REJECT (unfixable)
Valid confidence: HIGH, MEDIUM, LOW

UAE PINT-AE rules (v1.0.1):
- TRN: 15 digits starting with 1, ending with 03 (scheme 0235)
- VAT categories: S (5%), Z (0%), E (exempt), AE (reverse charge), O (not subject), K (intra-GCC)
- Doc types: 380 (invoice), 381 (credit note), 383 (debit note), 389 (self-billing)
- Currency: AED default, non-AED requires exchange rate
- Emirates: AJM, AUH, DXB, FUJ, RAK, SHJ, UAQ
- Seller address: street + city + subdivision (emirate) + country required
- Payment means: UNECE 4461 code list
- UOM codes: UNECE Rec.20
- All totals must reconcile: line_net + VAT = total_incl_vat"""


def _build_ai_prompt(ctx: InvoiceContext) -> str:
    """Build the user prompt with invoice context and failures."""
    lines_str = ""
    if ctx.lines:
        lines_str = "\nLine items:\n"
        for i, ln in enumerate(ctx.lines):
            lines_str += (
                f"  Line {i + 1}: {ln.get('description', '?')} | "
                f"Qty: {ln.get('quantity', '?')} {ln.get('uom', 'EA')} | "
                f"Price: {ln.get('unit_price', '?')} | "
                f"VAT: {ln.get('vat_rate', '?')}% ({ln.get('vat_category', 'S')}) | "
                f"HSN: {ln.get('item_code', 'none')}\n"
            )

    failures_str = ""
    for f in ctx.failed_rules:
        failures_str += f"  - {f.rule_id} [{f.category}] ({f.severity}): {f.error_message}"
        if f.field_path:
            failures_str += f" [field: {f.field_path}]"
        if f.actual_value:
            failures_str += f" [actual: {f.actual_value}]"
        if f.expected_value:
            failures_str += f" [expected: {f.expected_value}]"
        failures_str += "\n"

    addr_str = ""
    if ctx.seller_address:
        a = ctx.seller_address
        addr_str = f"\nSeller Address: {a.get('line1', '?')}, {a.get('city', '?')}, {a.get('subdivision', '?')}, {a.get('country_code', '?')}"
    if ctx.buyer_address:
        a = ctx.buyer_address
        addr_str += f"\nBuyer Address: {a.get('line1', '?')}, {a.get('city', '?')}, {a.get('subdivision', '?')}, {a.get('country_code', '?')}"

    return f"""Analyze this invoice's validation failures and provide fixes:

Invoice: {ctx.invoice_number} (ID: {ctx.invoice_id})
Type: {ctx.document_type_code} | Date: {ctx.invoice_date} | Currency: {ctx.currency_code}
Seller: {ctx.seller_name} (TRN: {ctx.seller_trn})
Buyer: {ctx.buyer_name} (TRN: {ctx.buyer_trn}){addr_str}
Payment Means: {ctx.payment_means_code or 'not set'} | Due: {ctx.due_date or 'not set'}
Subtotal: {ctx.subtotal} | VAT: {ctx.total_vat} | Total: {ctx.total_amount}
{lines_str}
Failed validation rules ({len(ctx.failed_rules)} failures):
{failures_str}
Provide diagnosis, fix recommendations, and confidence for each failure. Reply ONLY with JSON."""


def _parse_ai_response(response_text: str, failed_rules: list) -> list:
    """Parse LLM JSON response into Resolution objects."""
    resolutions = []
    try:
        clean = response_text.strip()
        clean = re.sub(r"^```(?:json)?\s*", "", clean)
        clean = re.sub(r"\s*```$", "", clean)
        data = json.loads(clean)

        rule_ids_seen = set()
        for res in data.get("resolutions", []):
            rule_id = res.get("rule_id", "")
            if rule_id in rule_ids_seen:
                continue
            rule_ids_seen.add(rule_id)

            try:
                action = ResolutionAction[res.get("action", "ESCALATE")]
            except KeyError:
                action = ResolutionAction.ESCALATE
            try:
                confidence = Confidence[res.get("confidence", "LOW")]
            except KeyError:
                confidence = Confidence.LOW

            resolutions.append(Resolution(
                rule_id=rule_id,
                action=action,
                confidence=confidence,
                diagnosis=res.get("diagnosis", "AI analysis provided"),
                suggested_fix=res.get("suggested_fix", "See diagnosis"),
                fix_field=res.get("fix_field", ""),
                fix_value=str(res.get("fix_value", "")),
                reasoning=res.get("reasoning", ""),
            ))

    except (json.JSONDecodeError, KeyError, ValueError) as e:
        logger.error(f"Failed to parse AI response: {e}. Raw: {response_text[:300]}")
        for rule in failed_rules:
            resolutions.append(Resolution(
                rule_id=rule.rule_id,
                action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis=f"AI response parsing failed: {str(e)[:100]}",
                suggested_fix="Manual review required",
                reasoning=f"Could not parse LLM response. Raw: {response_text[:200]}",
            ))
    return resolutions


# ═══════════════════════════════════════════════════════════
# SHARED ANALYSIS BUILDER
# ═══════════════════════════════════════════════════════════

def _build_analysis(
    ctx, resolutions, ai_model, provider, latency_ms,
    input_tokens, output_tokens, deterministic_count, ai_resolved_count,
) -> ExceptionAnalysis:
    auto_fixable = sum(1 for r in resolutions if r.action == ResolutionAction.AUTO_FIX)
    needs_review = sum(1 for r in resolutions if r.action in (
        ResolutionAction.AI_SUGGEST, ResolutionAction.ESCALATE
    ))
    has_critical = any(
        r.confidence == Confidence.LOW and r.action == ResolutionAction.ESCALATE
        for r in resolutions
    )

    conf_map = {Confidence.HIGH: 0.95, Confidence.MEDIUM: 0.7, Confidence.LOW: 0.3}
    conf_scores = [conf_map.get(r.confidence, 0.5) for r in resolutions]
    avg_conf = sum(conf_scores) / len(conf_scores) if conf_scores else 0.0

    if has_critical or any(r.action == ResolutionAction.REJECT for r in resolutions):
        priority = "CRITICAL"
    elif needs_review > auto_fixable:
        priority = "HIGH"
    elif needs_review > 0:
        priority = "MEDIUM"
    else:
        priority = "LOW"

    if auto_fixable == len(resolutions):
        est_time = "instant"
    elif needs_review <= 2:
        est_time = "minutes"
    elif needs_review <= 5:
        est_time = "hours"
    else:
        est_time = "manual"

    parts = []
    if auto_fixable:
        parts.append(f"{auto_fixable} auto-fixable")
    if needs_review:
        parts.append(f"{needs_review} need review")
    summary = f"{len(ctx.failed_rules)} failures: {', '.join(parts) if parts else 'analysis complete'}"

    return ExceptionAnalysis(
        invoice_id=ctx.invoice_id,
        invoice_number=ctx.invoice_number,
        total_failures=len(ctx.failed_rules),
        auto_fixable=auto_fixable,
        needs_review=needs_review,
        resolutions=resolutions,
        summary=summary,
        priority=priority,
        estimated_fix_time=est_time,
        confidence_score=round(avg_conf, 3),
        ai_model_used=ai_model,
        provider_used=provider,
        latency_ms=latency_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        analyzed_at=datetime.now(timezone.utc).isoformat(),
        deterministic_count=deterministic_count,
        ai_resolved_count=ai_resolved_count,
    )


# ═══════════════════════════════════════════════════════════
# MAIN ANALYZER (sync)
# ═══════════════════════════════════════════════════════════

def analyze_exceptions(
    ctx: InvoiceContext,
    ai_call: Optional[Callable] = None,
) -> ExceptionAnalysis:
    """
    Analyze validation failures and propose resolutions.

    Phase 1: Deterministic pattern-matching (instant)
    Phase 2: LLM analysis via ai_call for remaining failures

    Args:
        ctx: Invoice context with failed rules
        ai_call: callable(system_prompt, user_prompt) -> str
                 For production: ResilientLLMClient.call_simple
                 Or pass ResilientLLMClient directly for full metadata.
    """
    resolutions = []
    ai_needed = []
    deterministic_count = 0

    for rule in ctx.failed_rules:
        det = _resolve_deterministic(ctx, rule)
        if det:
            resolutions.append(det)
            deterministic_count += 1
        else:
            ai_needed.append(rule)

    ai_model = ""
    provider = ""
    latency_ms = 0.0
    input_tokens = 0
    output_tokens = 0
    ai_resolved_count = 0

    if ai_needed and ai_call:
        ai_ctx = InvoiceContext(
            invoice_id=ctx.invoice_id, invoice_number=ctx.invoice_number,
            document_type_code=ctx.document_type_code, invoice_date=ctx.invoice_date,
            currency_code=ctx.currency_code, seller_trn=ctx.seller_trn,
            buyer_trn=ctx.buyer_trn, buyer_name=ctx.buyer_name,
            seller_name=ctx.seller_name, seller_address=ctx.seller_address,
            buyer_address=ctx.buyer_address, payment_means_code=ctx.payment_means_code,
            due_date=ctx.due_date, subtotal=ctx.subtotal,
            total_vat=ctx.total_vat, total_amount=ctx.total_amount,
            vat_rate=ctx.vat_rate, exchange_rate=ctx.exchange_rate,
            lines=ctx.lines, failed_rules=ai_needed,
        )
        try:
            # Check if ai_call is a ResilientLLMClient for full metadata
            try:
                from app.services.llm_provider import ResilientLLMClient
                if isinstance(ai_call, ResilientLLMClient):
                    resp = ai_call.call(AI_SYSTEM_PROMPT, _build_ai_prompt(ai_ctx))
                    if resp.error:
                        raise RuntimeError(resp.error)
                    response_text = resp.text
                    ai_model = resp.model
                    provider = resp.provider
                    latency_ms = resp.latency_ms
                    input_tokens = resp.input_tokens
                    output_tokens = resp.output_tokens
                else:
                    response_text = ai_call(AI_SYSTEM_PROMPT, _build_ai_prompt(ai_ctx))
                    ai_model = "unknown"
                    provider = "custom"
            except ImportError:
                response_text = ai_call(AI_SYSTEM_PROMPT, _build_ai_prompt(ai_ctx))
                ai_model = "unknown"
                provider = "custom"

            ai_resolutions = _parse_ai_response(response_text, ai_needed)
            resolutions.extend(ai_resolutions)
            ai_resolved_count = len(ai_resolutions)

        except Exception as e:
            logger.error(f"AI resolution failed: {e}")
            for rule in ai_needed:
                resolutions.append(Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                    confidence=Confidence.LOW,
                    diagnosis=f"AI service unavailable: {str(e)[:100]}",
                    suggested_fix="Manual review required",
                    reasoning="AI analysis could not be performed. Escalating for human review.",
                ))

    elif ai_needed:
        for rule in ai_needed:
            resolutions.append(Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis=f"Rule {rule.rule_id} failed: {rule.error_message}",
                suggested_fix="Manual review required (AI not configured)",
                reasoning="No AI service configured.",
            ))

    return _build_analysis(ctx, resolutions, ai_model, provider, latency_ms,
                           input_tokens, output_tokens, deterministic_count, ai_resolved_count)


# ═══════════════════════════════════════════════════════════
# ASYNC ANALYZER (for FastAPI endpoints)
# ═══════════════════════════════════════════════════════════

async def analyze_exceptions_async(
    ctx: InvoiceContext,
    llm_client=None,
) -> ExceptionAnalysis:
    """
    Async version for FastAPI. Uses ResilientLLMClient.acall.
    """
    resolutions = []
    ai_needed = []
    deterministic_count = 0

    for rule in ctx.failed_rules:
        det = _resolve_deterministic(ctx, rule)
        if det:
            resolutions.append(det)
            deterministic_count += 1
        else:
            ai_needed.append(rule)

    ai_model = ""
    provider = ""
    latency_ms = 0.0
    input_tokens = 0
    output_tokens = 0
    ai_resolved_count = 0

    if ai_needed and llm_client:
        ai_ctx = InvoiceContext(
            invoice_id=ctx.invoice_id, invoice_number=ctx.invoice_number,
            document_type_code=ctx.document_type_code, invoice_date=ctx.invoice_date,
            currency_code=ctx.currency_code, seller_trn=ctx.seller_trn,
            buyer_trn=ctx.buyer_trn, buyer_name=ctx.buyer_name,
            seller_name=ctx.seller_name, seller_address=ctx.seller_address,
            buyer_address=ctx.buyer_address, payment_means_code=ctx.payment_means_code,
            due_date=ctx.due_date, subtotal=ctx.subtotal,
            total_vat=ctx.total_vat, total_amount=ctx.total_amount,
            vat_rate=ctx.vat_rate, exchange_rate=ctx.exchange_rate,
            lines=ctx.lines, failed_rules=ai_needed,
        )
        try:
            resp = await llm_client.acall(AI_SYSTEM_PROMPT, _build_ai_prompt(ai_ctx))
            if resp.error:
                raise RuntimeError(resp.error)
            ai_resolutions = _parse_ai_response(resp.text, ai_needed)
            resolutions.extend(ai_resolutions)
            ai_model = resp.model
            provider = resp.provider
            latency_ms = resp.latency_ms
            input_tokens = resp.input_tokens
            output_tokens = resp.output_tokens
            ai_resolved_count = len(ai_resolutions)
        except Exception as e:
            logger.error(f"Async AI resolution failed: {e}")
            for rule in ai_needed:
                resolutions.append(Resolution(
                    rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                    confidence=Confidence.LOW,
                    diagnosis=f"AI service unavailable: {str(e)[:100]}",
                    suggested_fix="Manual review required",
                    reasoning="Async AI analysis failed.",
                ))
    elif ai_needed:
        for rule in ai_needed:
            resolutions.append(Resolution(
                rule_id=rule.rule_id, action=ResolutionAction.ESCALATE,
                confidence=Confidence.LOW,
                diagnosis=f"Rule {rule.rule_id} failed: {rule.error_message}",
                suggested_fix="Manual review required (AI not configured)",
                reasoning="No AI service configured.",
            ))

    return _build_analysis(ctx, resolutions, ai_model, provider, latency_ms,
                           input_tokens, output_tokens, deterministic_count, ai_resolved_count)


# ═══════════════════════════════════════════════════════════
# APPLY FIXES + ORM BRIDGE
# ═══════════════════════════════════════════════════════════

def apply_auto_fixes(analysis: ExceptionAnalysis) -> dict:
    """Extract HIGH confidence AUTO_FIX resolutions as field -> value dict."""
    fixes = {}
    for r in analysis.resolutions:
        if r.action == ResolutionAction.AUTO_FIX and r.confidence == Confidence.HIGH:
            if r.fix_field and r.fix_value:
                fixes[r.fix_field] = r.fix_value
    return fixes


def build_exception_update(analysis: ExceptionAnalysis) -> dict:
    """Build dict for updating Exception_ ORM model."""
    auto_fixes = apply_auto_fixes(analysis)
    if auto_fixes:
        agent_action = "AUTO_RESOLVED"
        status = "RESOLVED"
    elif analysis.needs_review > 0:
        agent_action = "AI_REVIEWED"
        status = "IN_PROGRESS"
    else:
        agent_action = "ANALYZED"
        status = "OPEN"

    return {
        "agent_action": agent_action,
        "agent_attempts": 1,
        "confidence_score": Decimal(str(analysis.confidence_score)),
        "resolution_details": {
            "summary": analysis.summary,
            "priority": analysis.priority,
            "auto_fixes": auto_fixes,
            "resolutions": [
                {
                    "rule_id": r.rule_id,
                    "action": r.action.value,
                    "confidence": r.confidence.value,
                    "diagnosis": r.diagnosis,
                    "suggested_fix": r.suggested_fix,
                    "fix_field": r.fix_field,
                    "fix_value": r.fix_value,
                    "reasoning": r.reasoning,
                }
                for r in analysis.resolutions
            ],
            "ai_model": analysis.ai_model_used,
            "provider": analysis.provider_used,
            "latency_ms": analysis.latency_ms,
            "tokens": {"input": analysis.input_tokens, "output": analysis.output_tokens},
            "analyzed_at": analysis.analyzed_at,
            "deterministic_count": analysis.deterministic_count,
            "ai_resolved_count": analysis.ai_resolved_count,
        },
        "status": status,
        "priority": analysis.priority,
    }


def analyze_batch(contexts: list, ai_call=None) -> list:
    """Analyze multiple invoices."""
    return [analyze_exceptions(ctx, ai_call=ai_call) for ctx in contexts]


async def analyze_batch_async(contexts: list, llm_client=None) -> list:
    """Async batch analysis with concurrent LLM calls."""
    import asyncio
    tasks = [analyze_exceptions_async(ctx, llm_client=llm_client) for ctx in contexts]
    return await asyncio.gather(*tasks)


def build_context_from_orm(invoice, validation_results=None) -> InvoiceContext:
    """Build InvoiceContext from ORM models."""
    lines = []
    if hasattr(invoice, "lines"):
        for ln in invoice.lines:
            lines.append({
                "description": getattr(ln, "description", ""),
                "quantity": str(getattr(ln, "quantity", 1)),
                "unit_price": str(getattr(ln, "unit_price", 0)),
                "vat_rate": str(getattr(ln, "vat_rate", 5)),
                "vat_category": getattr(ln, "vat_category", "S"),
                "item_code": getattr(ln, "item_code", ""),
                "uom": getattr(ln, "uom", "EA"),
            })

    failed_rules = []
    if validation_results:
        for vr in validation_results:
            if not vr.passed:
                failed_rules.append(FailedRule(
                    rule_id=vr.rule_id,
                    rule_name=getattr(vr, "rule_name", vr.rule_id),
                    category=getattr(vr, "rule_category", "PINT"),
                    severity=getattr(vr, "severity", "FATAL"),
                    error_message=getattr(vr, "error_message", "") or "",
                    field_path=getattr(vr, "field_path", "") or "",
                    actual_value=getattr(vr, "actual_value", "") or "",
                    expected_value=getattr(vr, "expected_value", "") or "",
                ))

    return InvoiceContext(
        invoice_id=str(invoice.id),
        invoice_number=invoice.invoice_number,
        document_type_code=getattr(invoice, "document_type_code", "380"),
        invoice_date=str(getattr(invoice, "invoice_date", "")),
        currency_code=getattr(invoice, "currency_code", "AED"),
        seller_trn=getattr(invoice, "seller_trn", "") or "100234567890003",
        seller_name=getattr(invoice, "seller_name", "") or "",
        buyer_trn=getattr(invoice, "buyer_trn", "") or "",
        buyer_name=getattr(invoice, "buyer_name", "") or "",
        subtotal=Decimal(str(invoice.subtotal)),
        total_vat=Decimal(str(invoice.total_vat)),
        total_amount=Decimal(str(invoice.total_amount)),
        seller_address=getattr(invoice, "seller_address", {}) or {},
        buyer_address=getattr(invoice, "buyer_address", {}) or {},
        payment_means_code=getattr(invoice, "payment_means_code", "") or "",
        due_date=str(getattr(invoice, "due_date", "") or ""),
        lines=lines,
        failed_rules=failed_rules,
    )
