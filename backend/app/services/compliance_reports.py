"""
Aarama E-Invoicing — Compliance Reports Service
Generates FTA-format invoice registers, VAT return summaries,
and compliance analytics for UAE e-invoicing requirements.

Report Types:
  1. FTA Invoice Register — per Ministerial Decision 243, Article 6
  2. VAT Return Summary — per Federal Decree-Law No. 8 of 2017
  3. Compliance Scorecard — validation pass rates, penalty exposure
  4. Exception Aging Report — open exceptions by age bucket

All reports are stateless — accept invoice data dicts, return structured output.
Production: would query DB with tenant_id + date range.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Optional
import csv
import io


# ═══════════════════════════════════════════════════════════
# TYPES
# ═══════════════════════════════════════════════════════════

class ReportPeriod(Enum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUAL = "annual"
    CUSTOM = "custom"


class VATCategory(Enum):
    STANDARD = "S"
    ZERO_RATED = "Z"
    EXEMPT = "E"
    OUT_OF_SCOPE = "O"
    REVERSE_CHARGE = "AE"


@dataclass
class ReportMeta:
    """Metadata for any report."""
    report_type: str
    tenant_name: str = ""
    tenant_trn: str = ""
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    currency: str = "AED"
    total_records: int = 0


# ═══════════════════════════════════════════════════════════
# 1. FTA INVOICE REGISTER
# ═══════════════════════════════════════════════════════════
# Required by Ministerial Decision 243, Article 6
# Must include: invoice number, date, buyer TRN, amounts, VAT

@dataclass
class RegisterEntry:
    """Single row in FTA invoice register."""
    invoice_number: str
    invoice_date: str
    document_type: str          # Invoice / Credit Note / Debit Note / Self-Billing
    buyer_name: str
    buyer_trn: str
    currency: str
    taxable_amount: Decimal      # Amount excluding VAT
    vat_amount: Decimal
    total_amount: Decimal        # Amount including VAT
    vat_category: str            # S / Z / E / O / AE
    vat_rate: Decimal
    validation_status: str       # PASSED / FAILED / PENDING
    submission_status: str       # SUBMITTED / PENDING / FAILED
    state: str                   # Current invoice state


@dataclass
class FTAInvoiceRegister:
    """FTA Invoice Register report."""
    meta: ReportMeta
    entries: list[RegisterEntry] = field(default_factory=list)

    # Aggregates
    total_taxable: Decimal = Decimal("0")
    total_vat: Decimal = Decimal("0")
    total_amount: Decimal = Decimal("0")
    count_by_type: dict = field(default_factory=dict)
    count_by_vat_category: dict = field(default_factory=dict)
    count_by_status: dict = field(default_factory=dict)


DOC_TYPE_LABELS = {
    "380": "Tax Invoice",
    "381": "Credit Note",
    "383": "Debit Note",
    "389": "Self-Billing Invoice",
    "81": "Free Trade Zone",
}


def generate_invoice_register(
    invoices: list[dict],
    tenant_name: str = "",
    tenant_trn: str = "",
    period_start: Optional[date] = None,
    period_end: Optional[date] = None,
) -> FTAInvoiceRegister:
    """
    Generate FTA Invoice Register from invoice data dicts.

    Each invoice dict should match SandboxValidationRequest or DB export format:
      - invoice_number, issue_date, type_code, currency_code
      - buyer_name, buyer_vat_id
      - sum_line_net / total_vat / total_incl_vat
      - lines[].vat_info.vat_category_code, vat_rate
      - state, validation_status (optional)
    """
    register = FTAInvoiceRegister(
        meta=ReportMeta(
            report_type="FTA Invoice Register",
            tenant_name=tenant_name,
            tenant_trn=tenant_trn,
            period_start=period_start,
            period_end=period_end,
        )
    )

    for inv in invoices:
        type_code = str(inv.get("type_code", "380"))
        doc_type = DOC_TYPE_LABELS.get(type_code, f"Document ({type_code})")

        # Get primary VAT category from first line
        lines = inv.get("lines", [])
        primary_cat = "S"
        primary_rate = Decimal("5")
        if lines:
            first_vat = lines[0].get("vat_info", {})
            primary_cat = first_vat.get("vat_category_code", "S")
            primary_rate = _dec(first_vat.get("vat_rate", "5"))

        taxable = _dec(inv.get("sum_line_net") or inv.get("total_excl_vat") or inv.get("subtotal", "0"))
        vat = _dec(inv.get("total_vat", "0"))
        total = _dec(inv.get("total_incl_vat") or inv.get("total_amount", "0"))
        if total == Decimal("0"):
            total = taxable + vat

        val_status = inv.get("validation_status", "PENDING")
        sub_status = inv.get("submission_status", "PENDING")
        state = inv.get("state", "RECEIVED")

        entry = RegisterEntry(
            invoice_number=str(inv.get("invoice_number", "")),
            invoice_date=str(inv.get("issue_date") or inv.get("invoice_date", "")),
            document_type=doc_type,
            buyer_name=str(inv.get("buyer_name", "")),
            buyer_trn=str(inv.get("buyer_vat_id") or inv.get("buyer_trn", "")),
            currency=str(inv.get("currency_code", "AED")),
            taxable_amount=taxable,
            vat_amount=vat,
            total_amount=total,
            vat_category=primary_cat,
            vat_rate=primary_rate,
            validation_status=val_status,
            submission_status=sub_status,
            state=state,
        )
        register.entries.append(entry)

        # Aggregates
        register.total_taxable += taxable
        register.total_vat += vat
        register.total_amount += total
        register.count_by_type[doc_type] = register.count_by_type.get(doc_type, 0) + 1
        register.count_by_vat_category[primary_cat] = register.count_by_vat_category.get(primary_cat, 0) + 1
        register.count_by_status[val_status] = register.count_by_status.get(val_status, 0) + 1

    register.meta.total_records = len(register.entries)
    return register


def register_to_csv(register: FTAInvoiceRegister) -> str:
    """Export FTA Invoice Register to CSV string."""
    out = io.StringIO()
    writer = csv.writer(out)

    # Header rows
    writer.writerow(["FTA Invoice Register"])
    writer.writerow(["Tenant", register.meta.tenant_name, "TRN", register.meta.tenant_trn])
    writer.writerow(["Period", str(register.meta.period_start or ""), "to", str(register.meta.period_end or "")])
    writer.writerow(["Generated", register.meta.generated_at.isoformat()])
    writer.writerow([])

    # Column headers
    writer.writerow([
        "Invoice No", "Date", "Type", "Buyer Name", "Buyer TRN",
        "Currency", "Taxable Amount", "VAT Amount", "Total Amount",
        "VAT Category", "VAT Rate %", "Validation", "Submission", "State",
    ])

    for e in register.entries:
        writer.writerow([
            e.invoice_number, e.invoice_date, e.document_type,
            e.buyer_name, e.buyer_trn, e.currency,
            str(e.taxable_amount), str(e.vat_amount), str(e.total_amount),
            e.vat_category, str(e.vat_rate),
            e.validation_status, e.submission_status, e.state,
        ])

    # Totals
    writer.writerow([])
    writer.writerow(["TOTALS", "", "", "", "", "",
                     str(register.total_taxable), str(register.total_vat),
                     str(register.total_amount)])
    writer.writerow(["Total Records", register.meta.total_records])

    return out.getvalue()


# ═══════════════════════════════════════════════════════════
# 2. VAT RETURN SUMMARY
# ═══════════════════════════════════════════════════════════
# Maps to UAE VAT Return Form 201 boxes

@dataclass
class VATBox:
    """Single box in VAT return form."""
    box_number: str
    description: str
    amount: Decimal = Decimal("0")
    vat: Decimal = Decimal("0")
    invoice_count: int = 0
    adjustment: Decimal = Decimal("0")


@dataclass
class VATReturnSummary:
    """UAE VAT Return Form 201 summary."""
    meta: ReportMeta
    boxes: list[VATBox] = field(default_factory=list)
    total_output_vat: Decimal = Decimal("0")      # VAT on sales
    total_input_vat: Decimal = Decimal("0")        # VAT on purchases (if available)
    net_vat_due: Decimal = Decimal("0")            # Output - Input
    total_supplies: Decimal = Decimal("0")


def generate_vat_return(
    invoices: list[dict],
    tenant_name: str = "",
    tenant_trn: str = "",
    period_start: Optional[date] = None,
    period_end: Optional[date] = None,
    input_vat: Decimal = Decimal("0"),
) -> VATReturnSummary:
    """
    Generate VAT Return Summary (Form 201 boxes) from sales invoices.

    Box mapping:
      Box 1: Standard rated supplies (5%)
      Box 2: Tax refunds for tourists
      Box 3: Supplies subject to reverse charge
      Box 4: Zero-rated supplies
      Box 5: Exempt supplies
      Box 6: Goods imported to UAE
      Box 7: Adjustments to output VAT
      Box 8: Total output VAT due (sum of boxes 1-7 VAT)
      Box 9: Standard rated expenses
      Box 10: Input VAT recoverable
      Box 11: Net VAT due (Box 8 - Box 10)
    """
    # Accumulators per category
    std_amount = Decimal("0")
    std_vat = Decimal("0")
    std_count = 0
    zero_amount = Decimal("0")
    zero_count = 0
    exempt_amount = Decimal("0")
    exempt_count = 0
    rc_amount = Decimal("0")
    rc_vat = Decimal("0")
    rc_count = 0
    oos_amount = Decimal("0")
    oos_count = 0

    for inv in invoices:
        lines = inv.get("lines", [])
        for line in lines:
            vat_info = line.get("vat_info", {})
            cat = vat_info.get("vat_category_code", "S")
            rate = _dec(vat_info.get("vat_rate", "5"))
            line_net = _dec(line.get("line_net_amount", "0"))
            line_vat = (line_net * rate / Decimal("100")).quantize(Decimal("0.01"), ROUND_HALF_UP)

            if cat == "S":
                std_amount += line_net
                std_vat += line_vat
                std_count += 1
            elif cat == "Z":
                zero_amount += line_net
                zero_count += 1
            elif cat == "E":
                exempt_amount += line_net
                exempt_count += 1
            elif cat == "AE":
                rc_amount += line_net
                rc_vat += line_vat
                rc_count += 1
            elif cat == "O":
                oos_amount += line_net
                oos_count += 1

    # Build boxes
    boxes = [
        VATBox("1a", "Standard rated supplies in Abu Dhabi", std_amount, std_vat, std_count),
        VATBox("1b", "Standard rated supplies in Dubai", Decimal("0"), Decimal("0"), 0),
        VATBox("1c", "Standard rated supplies in Sharjah", Decimal("0"), Decimal("0"), 0),
        VATBox("1d", "Standard rated supplies in other emirates", Decimal("0"), Decimal("0"), 0),
        VATBox("2", "Tax refunds provided to tourists", Decimal("0"), Decimal("0"), 0),
        VATBox("3", "Supplies subject to reverse charge", rc_amount, rc_vat, rc_count),
        VATBox("4", "Zero-rated supplies", zero_amount, Decimal("0"), zero_count),
        VATBox("5", "Exempt supplies", exempt_amount, Decimal("0"), exempt_count),
        VATBox("6a", "Goods imported into the UAE", Decimal("0"), Decimal("0"), 0),
        VATBox("6b", "Adjustments for goods imported", Decimal("0"), Decimal("0"), 0),
        VATBox("7", "Adjustments to output VAT", Decimal("0"), Decimal("0"), 0),
    ]

    total_output = std_vat + rc_vat
    total_supplies = std_amount + zero_amount + exempt_amount + rc_amount + oos_amount

    boxes.append(VATBox("8", "Total value of output VAT due", total_supplies, total_output))
    boxes.append(VATBox("9", "Standard rated expenses", Decimal("0"), input_vat))
    boxes.append(VATBox("10", "Total value of input VAT recoverable", Decimal("0"), input_vat))

    net_due = total_output - input_vat
    boxes.append(VATBox("11", "Net VAT due (or reclaimable)", Decimal("0"), net_due))

    return VATReturnSummary(
        meta=ReportMeta(
            report_type="VAT Return Summary (Form 201)",
            tenant_name=tenant_name,
            tenant_trn=tenant_trn,
            period_start=period_start,
            period_end=period_end,
        ),
        boxes=boxes,
        total_output_vat=total_output,
        total_input_vat=input_vat,
        net_vat_due=net_due,
        total_supplies=total_supplies,
    )


def vat_return_to_csv(summary: VATReturnSummary) -> str:
    """Export VAT Return Summary to CSV."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["UAE VAT Return Summary (Form 201)"])
    writer.writerow(["Tenant", summary.meta.tenant_name, "TRN", summary.meta.tenant_trn])
    writer.writerow(["Period", str(summary.meta.period_start or ""), "to", str(summary.meta.period_end or "")])
    writer.writerow([])
    writer.writerow(["Box", "Description", "Amount (AED)", "VAT (AED)", "Invoices"])
    for box in summary.boxes:
        writer.writerow([box.box_number, box.description, str(box.amount), str(box.vat), box.invoice_count])
    writer.writerow([])
    writer.writerow(["Total Output VAT", "", "", str(summary.total_output_vat)])
    writer.writerow(["Total Input VAT", "", "", str(summary.total_input_vat)])
    writer.writerow(["Net VAT Due", "", "", str(summary.net_vat_due)])
    return out.getvalue()


# ═══════════════════════════════════════════════════════════
# 3. COMPLIANCE SCORECARD
# ═══════════════════════════════════════════════════════════

@dataclass
class ComplianceScorecard:
    """Compliance health metrics for a period."""
    meta: ReportMeta
    total_invoices: int = 0
    validated: int = 0
    passed: int = 0
    failed: int = 0
    submitted: int = 0
    pending: int = 0
    pass_rate: float = 0.0
    submission_rate: float = 0.0

    # Penalty exposure (per Cabinet Decision 106)
    estimated_penalty: Decimal = Decimal("0")
    penalty_breakdown: list = field(default_factory=list)

    # Top failure rules
    top_failures: list = field(default_factory=list)

    # Trend (month-over-month)
    previous_pass_rate: float = 0.0
    trend_direction: str = ""  # "improving" / "declining" / "stable"

    # Compliance level
    compliance_level: str = ""  # "GREEN" / "YELLOW" / "RED"


def generate_scorecard(
    invoices: list[dict],
    validation_results: list[dict] = None,
    tenant_name: str = "",
    tenant_trn: str = "",
    period_start: Optional[date] = None,
    period_end: Optional[date] = None,
    previous_pass_rate: float = 0.0,
) -> ComplianceScorecard:
    """Generate compliance scorecard from invoice + validation data."""
    sc = ComplianceScorecard(
        meta=ReportMeta(
            report_type="Compliance Scorecard",
            tenant_name=tenant_name,
            tenant_trn=tenant_trn,
            period_start=period_start,
            period_end=period_end,
        ),
        total_invoices=len(invoices),
        previous_pass_rate=previous_pass_rate,
    )

    # Count statuses
    rule_failures = {}
    for inv in invoices:
        state = inv.get("state", "RECEIVED")
        val_status = inv.get("validation_status", "PENDING")

        if val_status == "PASSED":
            sc.passed += 1
            sc.validated += 1
        elif val_status == "FAILED":
            sc.failed += 1
            sc.validated += 1
        else:
            sc.pending += 1

        if state in ("SUBMITTED", "ACCEPTED", "DELIVERED"):
            sc.submitted += 1

        # Count failures by rule
        for failure in inv.get("failures", []):
            rule_id = failure.get("rule_id", "UNKNOWN")
            rule_failures[rule_id] = rule_failures.get(rule_id, 0) + 1

    sc.pass_rate = round((sc.passed / sc.validated * 100) if sc.validated > 0 else 0, 1)
    sc.submission_rate = round((sc.submitted / sc.total_invoices * 100) if sc.total_invoices > 0 else 0, 1)

    # Top failures
    sc.top_failures = sorted(
        [{"rule_id": k, "count": v} for k, v in rule_failures.items()],
        key=lambda x: x["count"], reverse=True
    )[:10]

    # Penalty estimation (simplified)
    if sc.failed > 0:
        monthly_penalty = min(max(sc.failed * 10, 1000), 10000)
        per_invoice_penalty = sc.failed * 10
        sc.estimated_penalty = Decimal(str(monthly_penalty + per_invoice_penalty))
        sc.penalty_breakdown = [
            {"type": "Monthly non-compliance (Art. 7.2)", "amount": monthly_penalty},
            {"type": "Per-invoice penalty (Art. 7.3)", "amount": per_invoice_penalty},
        ]

    # Trend
    if previous_pass_rate > 0:
        diff = sc.pass_rate - previous_pass_rate
        if diff > 2:
            sc.trend_direction = "improving"
        elif diff < -2:
            sc.trend_direction = "declining"
        else:
            sc.trend_direction = "stable"

    # Compliance level
    if sc.pass_rate >= 95:
        sc.compliance_level = "GREEN"
    elif sc.pass_rate >= 80:
        sc.compliance_level = "YELLOW"
    else:
        sc.compliance_level = "RED"

    return sc


# ═══════════════════════════════════════════════════════════
# 4. EXCEPTION AGING REPORT
# ═══════════════════════════════════════════════════════════

@dataclass
class AgingBucket:
    """Exception count by age."""
    label: str
    min_days: int
    max_days: int
    count: int = 0
    total_amount: Decimal = Decimal("0")
    invoices: list = field(default_factory=list)


@dataclass
class ExceptionAgingReport:
    """Exception aging analysis."""
    meta: ReportMeta
    buckets: list[AgingBucket] = field(default_factory=list)
    total_open: int = 0
    total_amount: Decimal = Decimal("0")
    avg_age_days: float = 0.0
    oldest_exception_days: int = 0


def generate_exception_aging(
    exceptions: list[dict],
    reference_date: Optional[date] = None,
    tenant_name: str = "",
) -> ExceptionAgingReport:
    """
    Generate exception aging report.

    Each exception dict:
      - opened_at: ISO date string
      - status: OPEN / IN_PROGRESS / RESOLVED
      - invoice_number, amount, priority
    """
    ref = reference_date or date.today()
    buckets = [
        AgingBucket("0-7 days", 0, 7),
        AgingBucket("8-14 days", 8, 14),
        AgingBucket("15-30 days", 15, 30),
        AgingBucket("31-60 days", 31, 60),
        AgingBucket("60+ days", 61, 9999),
    ]

    total_age = 0
    max_age = 0
    open_count = 0

    for exc in exceptions:
        if exc.get("status", "").upper() in ("RESOLVED", "CLOSED"):
            continue

        opened_str = exc.get("opened_at", "")
        if not opened_str:
            continue

        try:
            opened = date.fromisoformat(str(opened_str)[:10])
        except (ValueError, TypeError):
            continue

        age = (ref - opened).days
        amount = _dec(exc.get("amount", "0"))

        for bucket in buckets:
            if bucket.min_days <= age <= bucket.max_days:
                bucket.count += 1
                bucket.total_amount += amount
                bucket.invoices.append(exc.get("invoice_number", ""))
                break

        total_age += age
        max_age = max(max_age, age)
        open_count += 1

    report = ExceptionAgingReport(
        meta=ReportMeta(
            report_type="Exception Aging Report",
            tenant_name=tenant_name,
        ),
        buckets=buckets,
        total_open=open_count,
        total_amount=sum(b.total_amount for b in buckets),
        avg_age_days=round(total_age / open_count, 1) if open_count > 0 else 0,
        oldest_exception_days=max_age,
    )
    report.meta.total_records = open_count
    return report


# ═══════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════

def _dec(val, default="0") -> Decimal:
    """Safe decimal conversion."""
    if val is None:
        return Decimal(default)
    if isinstance(val, Decimal):
        return val
    try:
        return Decimal(str(val).replace(",", "").strip())
    except Exception:
        return Decimal(default)
