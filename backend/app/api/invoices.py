"""
Invoice API — CRUD + Validation + State Management
"""
import uuid
from decimal import Decimal
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.auth import AuthContext, require_auth, optional_auth, require_internal_key
from app.models import Invoice, InvoiceLine, Vendor, InvoiceStateHistory
from app.schemas.schemas import (
    InvoiceCreate, InvoiceListItem, InvoiceDetail,
    PaginatedResponse,
    SandboxValidationRequest, SandboxValidationResponse, SandboxRuleResult,
    BulkValidationRequest, BulkValidationResponse,
    EngineInfoResponse,
)

router = APIRouter(prefix="/invoices", tags=["Invoices"])



@router.post("", response_model=InvoiceDetail, status_code=201)
async def create_invoice(body: InvoiceCreate, auth: AuthContext = Depends(require_auth), db: AsyncSession = Depends(get_db)):
    """Create a new invoice with line items. Triggers validation in Session 07."""
    # Calculate totals from lines
    subtotal = Decimal("0")
    total_vat = Decimal("0")
    lines = []
    for i, line in enumerate(body.lines, 1):
        lt = (line.quantity * line.unit_price) - line.discount_amount
        va = (lt * line.vat_rate / Decimal("100")).quantize(Decimal("0.01"))
        subtotal += lt
        total_vat += va
        lines.append(InvoiceLine(
            line_number=i, description=line.description, item_code=line.item_code,
            unit_code=line.unit_code, quantity=line.quantity, unit_price=line.unit_price,
            line_total=lt, vat_category=line.vat_category, vat_rate=line.vat_rate,
            vat_amount=va, discount_amount=line.discount_amount,
            discount_reason=line.discount_reason,
        ))

    inv = Invoice(
        tenant_id=auth.tenant_id,
        vendor_id=body.vendor_id,
        invoice_number=body.invoice_number,
        document_type_code=body.document_type_code,
        invoice_date=body.invoice_date,
        due_date=body.due_date,
        currency_code=body.currency_code,
        buyer_name=body.buyer_name,
        buyer_trn=body.buyer_trn,
        source_type=body.source_type,
        subtotal=subtotal,
        total_vat=total_vat,
        total_amount=subtotal + total_vat,
        state="RECEIVED",
        lines=lines,
    )
    db.add(inv)
    # Record initial state
    db.add(InvoiceStateHistory(
        invoice_id=inv.id, from_state=None, to_state="RECEIVED",
        trigger="invoice_created", actor_type="user",
    ))
    await db.flush()

    # Reload with relationships — tenant_id filter is defence-in-depth here.
    # `inv` was just created with the correct tenant_id, but adding the filter
    # makes this query safe even if the surrounding logic ever changes.
    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.lines), selectinload(Invoice.validation_results),
                 selectinload(Invoice.state_history))
        .where(Invoice.id == inv.id)
        .where(Invoice.tenant_id == auth.tenant_id)
    )
    loaded = result.scalar_one()
    detail = _to_detail(loaded)
    return detail


@router.get("", response_model=PaginatedResponse)
async def list_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    state: str | None = None,
    vendor_id: uuid.UUID | None = None,
    search: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """List invoices with filters and pagination."""
    base = select(Invoice).where(Invoice.tenant_id == auth.tenant_id)

    if state:
        base = base.where(Invoice.state == state)
    if vendor_id:
        base = base.where(Invoice.vendor_id == vendor_id)
    if search:
        base = base.where(Invoice.invoice_number.ilike(f"%{search}%"))
    if date_from:
        base = base.where(Invoice.invoice_date >= date_from)
    if date_to:
        base = base.where(Invoice.invoice_date <= date_to)

    # Count
    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Fetch page
    offset = (page - 1) * page_size
    rows = await db.execute(
        base.options(selectinload(Invoice.vendor))
        .order_by(Invoice.created_at.desc())
        .offset(offset).limit(page_size)
    )
    invoices = rows.scalars().all()

    items = []
    for inv in invoices:
        item = InvoiceListItem(
            id=inv.id, invoice_number=inv.invoice_number,
            invoice_uuid=inv.invoice_uuid, document_type_code=inv.document_type_code,
            invoice_date=inv.invoice_date, currency_code=inv.currency_code,
            subtotal=inv.subtotal, total_vat=inv.total_vat, total_amount=inv.total_amount,
            state=inv.state, source_type=inv.source_type,
            vendor_name=inv.vendor.name if inv.vendor else None,
            buyer_name=inv.buyer_name, created_at=inv.created_at,
        )
        items.append(item.model_dump())

    pages = (total + page_size - 1) // page_size
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)


@router.get("/{invoice_id}", response_model=InvoiceDetail)
async def get_invoice(invoice_id: uuid.UUID, auth: AuthContext = Depends(require_auth), db: AsyncSession = Depends(get_db)):
    """Get full invoice detail with lines, validation results, state history."""
    result = await db.execute(
        select(Invoice)
        .options(
            selectinload(Invoice.lines),
            selectinload(Invoice.validation_results),
            selectinload(Invoice.state_history),
            selectinload(Invoice.vendor),
        )
        .where(and_(Invoice.id == invoice_id, Invoice.tenant_id == auth.tenant_id))
    )
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    return _to_detail(inv)


@router.post("/{invoice_id}/revalidate", response_model=InvoiceDetail)
async def revalidate_invoice(invoice_id: uuid.UUID, auth: AuthContext = Depends(require_auth), db: AsyncSession = Depends(get_db)):
    """Re-run full validation pipeline: validate (v2.1, 140+ rules) → generate UBL → stamp with QR + ECDSA."""
    from app.services.validation_service import validate_and_transition
    from app.services.ubl_generator import generate_ubl_from_orm
    from app.services.qr_stamp import stamp_invoice_from_orm

    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.lines), selectinload(Invoice.validation_results),
                 selectinload(Invoice.state_history), selectinload(Invoice.vendor))
        .where(and_(Invoice.id == invoice_id, Invoice.tenant_id == auth.tenant_id))
    )
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(404, "Invoice not found")

    # Step 1: Validate (140+ PINT AE rules, v2.1)
    outcome = await validate_and_transition(db, inv, skip_peppol=True)

    if not outcome.state_transition_allowed:
        raise HTTPException(409, f"Cannot validate from state: {inv.state}")

    # Step 2: If validated, generate UBL XML + QR stamp
    if outcome.report.passed and inv.state == "VALIDATED":
        xml, xml_hash = generate_ubl_from_orm(inv)
        inv.ubl_xml = xml
        inv.crypto_stamp = xml_hash
        stamp_result = stamp_invoice_from_orm(inv, xml)
        # Transition to READY
        inv.state = "READY"
        db.add(InvoiceStateHistory(
            invoice_id=inv.id, from_state="VALIDATED", to_state="READY",
            trigger="ubl_generated", actor_type="system",
        ))
        await db.flush()

    # Reload with fresh relationships
    await db.refresh(inv, ["lines", "validation_results", "state_history", "vendor"])

    # Lifecycle hook: email alert on validation failures
    if not outcome.report.passed:
        try:
            from app.services.lifecycle_hooks import after_validation
            failures = [{"rule_id": f.rule_id, "message": f.message} for f in outcome.report.failures]
            after_validation(inv.invoice_number, False, failures)
        except Exception:
            pass

    return _to_detail(inv)


@router.get("/{invoice_id}/validation")
async def get_validation_summary(invoice_id: uuid.UUID, auth: AuthContext = Depends(require_auth), db: AsyncSession = Depends(get_db)):
    """Get validation results summary for an invoice."""
    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.validation_results))
        .where(and_(Invoice.id == invoice_id, Invoice.tenant_id == auth.tenant_id))
    )
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    results = inv.validation_results
    return {
        "invoice_id": str(inv.id), "state": inv.state,
        "total_rules": len(results),
        "passed": sum(1 for r in results if r.passed),
        "failed": sum(1 for r in results if not r.passed),
        "results": [{"rule_id": r.rule_id, "passed": r.passed,
                      "severity": r.severity, "error_message": r.error_message}
                     for r in results],
    }


@router.post("/validate/sandbox", response_model=SandboxValidationResponse,
              tags=["Sandbox Validation"],
              summary="Validate an invoice (no DB required)",
              description="Run 140+ PINT-AE validation rules against an invoice payload. "
                          "Supports types 380 (invoice), 381 (credit note), 383 (debit note), "
                          "389 (self-billing), 81 (out-of-scope). No authentication or database needed.")
async def validate_sandbox(body: SandboxValidationRequest):
    """
    Sandbox validation — stateless, public, no persistence.
    Returns engine v2.1 validation report with 140+ rules.
    """
    from app.services.validation_engine_v2 import (
        InvoiceData, Address, LineData, ItemInfo, PriceDetails, LineVATInfo,
        PINTAEValidator, Severity,
    )
    from datetime import date as _date

    # Convert Pydantic request → v2 InvoiceData
    def _addr(a):
        if not a:
            return Address()
        return Address(
            line1=a.line1, line2=a.line2, city=a.city,
            subdivision=a.subdivision, country_code=a.country_code,
            postal_code=a.postal_code,
        )

    lines = []
    for ln in body.lines:
        lines.append(LineData(
            line_id=ln.line_id,
            quantity=ln.quantity, quantity_uom=ln.quantity_uom,
            line_net_amount=ln.line_net_amount,
            item=ItemInfo(
                name=ln.item.name, description=ln.item.description,
                standard_id=ln.item.standard_item_id,
                standard_id_scheme=ln.item.standard_item_scheme,
                classification_id=ln.item.commodity_classification,
                classification_scheme=ln.item.commodity_scheme,
            ),
            price=PriceDetails(
                net_price=ln.price.net_price,
                base_quantity=ln.price.base_quantity,
                gross_price=ln.price.gross_price,
                price_discount=ln.price.discount_amount,
            ),
            vat_info=LineVATInfo(
                vat_category_code=ln.vat_info.vat_category_code,
                vat_rate=ln.vat_info.vat_rate,
                exemption_reason_code=ln.vat_info.exemption_reason_code,
            ),
            period_start=_date.fromisoformat(ln.period_start) if ln.period_start else None,
            period_end=_date.fromisoformat(ln.period_end) if ln.period_end else None,
        ))

    inv = InvoiceData(
        invoice_id=body.invoice_number,
        invoice_number=body.invoice_number,
        issue_date=body.issue_date,
        type_code=body.type_code,
        currency_code=body.currency_code,
        seller_name=body.seller_name,
        seller_vat_id=body.seller_vat_id,
        seller_legal_id=body.seller_legal_id,
        seller_endpoint=body.seller_endpoint,
        seller_endpoint_scheme=body.seller_endpoint_scheme,
        seller_address=_addr(body.seller_address),
        buyer_name=body.buyer_name,
        buyer_vat_id=body.buyer_vat_id,
        buyer_legal_id=body.buyer_legal_id,
        buyer_endpoint=body.buyer_endpoint,
        buyer_endpoint_scheme=body.buyer_endpoint_scheme,
        buyer_address=_addr(body.buyer_address),
        sum_line_net=body.sum_line_net,
        total_vat=body.total_vat,
        total_excl_vat=body.total_excl_vat,
        total_incl_vat=body.total_incl_vat,
        amount_due=body.amount_due or body.total_incl_vat,
        due_date=body.due_date,
        payment_means_code=body.payment_means_code,
        notes=body.note,
        vat_point_date=body.tax_point_date,
        tax_currency_code=body.tax_currency_code,
        total_vat_accounting=body.tax_currency_amount,
        exchange_rate=body.exchange_rate,
        buyer_reference=body.buyer_reference,
        po_ref=body.order_reference,
        contract_ref=body.contract_reference,
        preceding_invoice_ref=body.preceding_invoice_ref,
        transaction_type_code=body.transaction_type,
        beneficiary_id=body.ftz_beneficiary,
        period_start=(_date.fromisoformat(body.summary_period_start) if body.summary_period_start else None),
        period_end=(_date.fromisoformat(body.summary_period_end) if body.summary_period_end else None),
        lines=lines,
    )

    validator = PINTAEValidator()
    report = validator.validate(inv)

    return _build_sandbox_response(report)


@router.post("/validate/bulk", response_model=BulkValidationResponse,
             tags=["Sandbox Validation"],
             summary="Validate multiple invoices (max 50)",
             description="Batch validation for up to 50 invoices in one API call. "
                         "Each invoice is validated independently with the full 140+ rule engine.")
async def validate_bulk(body: BulkValidationRequest):
    """Bulk sandbox validation — validate up to 50 invoices in one call."""
    results = []
    passed_count = 0
    for inv_req in body.invoices:
        # Re-use sandbox endpoint logic
        resp = await validate_sandbox(inv_req)
        results.append(resp)
        if resp.passed:
            passed_count += 1

    return BulkValidationResponse(
        total=len(results),
        passed=passed_count,
        failed=len(results) - passed_count,
        results=results,
    )


@router.get("/engine/info", response_model=EngineInfoResponse,
            tags=["Sandbox Validation"],
            summary="Validation engine capabilities",
            description="Returns engine version, supported document types, code lists, "
                        "VAT categories, and other metadata.")
async def engine_info(_: None = Depends(require_internal_key)):
    """Return validation engine capabilities and metadata.
    Protected by X-Internal-Key header. Not for partner/public access.
    """
    from app.services.validation_engine_v2 import (
        VALID_DOC_TYPES, VALID_CURRENCIES, VALID_UOM_CODES,
        VALID_COUNTRY_CODES, UAE_SUBDIVISIONS,
        PINTAEValidator, InvoiceData, ValidationReport,
    )

    DOC_TYPE_NAMES = {
        "380": "Commercial Invoice",
        "381": "Credit Note",
        "383": "Debit Note",
        "389": "Self-Billing Invoice",
        "81": "Out-of-Scope (FTZ/Designated Zone)",
    }

    VAT_CAT_NAMES = {
        "S": "Standard Rate (5%)",
        "Z": "Zero Rated",
        "E": "Exempt from Tax",
        "O": "Not Subject to VAT",
        "AE": "Reverse Charge",
        "AA": "Additional Standard Rate",
    }

    # Get version from a blank report
    version = ValidationReport(invoice_id="_").engine_version

    return EngineInfoResponse(
        engine_version=version,
        supported_document_types=DOC_TYPE_NAMES,
        supported_currencies=len(VALID_CURRENCIES),
        supported_uom_codes=len(VALID_UOM_CODES),
        supported_countries=len(VALID_COUNTRY_CODES),
        rule_categories=["PINT_SHARED", "PINT_AE_JURISDICTION", "ALIGNED_VAT", "CODE_LIST", "SELF_BILLING"],
        vat_categories=VAT_CAT_NAMES,
        emirate_codes=sorted(UAE_SUBDIVISIONS),
        pint_ae_spec_version="1.0.1",
        api_version="2.1.0",
    )


def _build_sandbox_response(report) -> SandboxValidationResponse:
    """Convert engine ValidationReport to API response.

    In production (SANDBOX_EXPOSE_RULE_IDS=false) we return error categories
    and human-readable messages but suppress the specific rule IDs (IBR-CO-15,
    SB-AE-007, etc.).  This prevents a partner from cataloguing our rule set
    and replicating it.  The information is still actionable — the field path
    and human message tell them what to fix — they just can't reverse-engineer
    our rule taxonomy from a series of validation calls.
    """
    from app.services.validation_engine_v2 import Severity
    from app.config import get_settings as _gs
    _expose_rule_ids = _gs().SANDBOX_EXPOSE_RULE_IDS

    failures = []
    warnings = []
    category_summary = {}

    for r in report.results:
        cat = r.rule_category.value if hasattr(r.rule_category, "value") else str(r.rule_category)
        sev = r.severity.value if hasattr(r.severity, "value") else str(r.severity)

        if cat not in category_summary:
            category_summary[cat] = {"total": 0, "passed": 0, "failed": 0}
        category_summary[cat]["total"] += 1

        if r.passed:
            category_summary[cat]["passed"] += 1
        else:
            category_summary[cat]["failed"] += 1
            # Strip rule_id in production — return category-level opaque identifier instead
            display_rule_id = r.rule_id if _expose_rule_ids else f"{cat}-ERR"
            entry = SandboxRuleResult(
                rule_id=display_rule_id,
                rule_name=display_rule_id,
                rule_category=cat,
                severity=sev,
                passed=False,
                error_message=r.error_message,   # human message kept — actionable for integration
                field_path=r.field_path,
            )
            if r.severity in (Severity.WARNING,) or sev == "warning":
                warnings.append(entry)
            else:
                failures.append(entry)

    return SandboxValidationResponse(
        invoice_id=report.invoice_id,
        passed=report.passed,
        total_rules=report.total_rules,
        rules_passed=report.total_rules - len(failures) - len(warnings),
        rules_failed=len(failures),
        engine_version=report.engine_version,
        failures=failures,
        warnings=warnings,
        summary=category_summary,
    )


@router.post("/{invoice_id}/submit")
async def submit_to_asp(invoice_id: uuid.UUID, auth: AuthContext = Depends(require_auth), db: AsyncSession = Depends(get_db)):
    """Submit invoice to ASP (Peppol Access Service Provider)."""
    from app.services.asp_submission import (
        submit_invoice as asp_submit, SubmissionRequest, ASPProvider,
        build_asp_submission_record,
    )

    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.lines), selectinload(Invoice.state_history))
        .where(and_(Invoice.id == invoice_id, Invoice.tenant_id == auth.tenant_id))
    )
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(404, "Invoice not found")
    if inv.state != "READY":
        raise HTTPException(409, f"Invoice must be in READY state, currently: {inv.state}")
    if not inv.ubl_xml:
        raise HTTPException(400, "UBL XML not generated. Run /revalidate first.")

    req = SubmissionRequest(
        invoice_id=str(inv.id), invoice_number=inv.invoice_number,
        invoice_uuid=str(inv.invoice_uuid), document_type_code=inv.document_type_code,
        seller_trn="100234567890003", buyer_trn=inv.buyer_trn,
        currency_code=inv.currency_code, total_amount=inv.total_amount,
        total_vat=inv.total_vat, ubl_xml=inv.ubl_xml,
        crypto_stamp=inv.crypto_stamp or "", qr_code_data=inv.qr_code_data or "",
    )

    # ASP provider selection: real provider if configured, sandbox otherwise
    from app.config import get_settings as _get_settings
    _settings = _get_settings()
    asp_provider_name = _settings.ASP_PROVIDER

    if asp_provider_name != "sandbox":
        try:
            from app.services.asp_providers import create_production_pipeline
            transport, asp_cfg = create_production_pipeline(asp_provider_name)
            outcome = asp_submit(req, provider=ASPProvider.PEPPOL_AE,
                                 transport=transport, config=asp_cfg)
        except (ValueError, Exception):
            outcome = asp_submit(req, provider=ASPProvider.SANDBOX)
            asp_provider_name = "sandbox"
    else:
        outcome = asp_submit(req, provider=ASPProvider.SANDBOX)

    # Persist ASP submission record
    from app.models import ASPSubmission
    asp_record = build_asp_submission_record(req, outcome)
    asp_record["asp_provider"] = asp_provider_name
    db.add(ASPSubmission(**asp_record))

    # State transition
    old_state = inv.state
    inv.state = outcome.new_invoice_state
    db.add(InvoiceStateHistory(
        invoice_id=inv.id, from_state=old_state, to_state=outcome.new_invoice_state,
        trigger=outcome.trigger, actor_type="system",
    ))
    await db.flush()

    return {
        "invoice_id": str(inv.id), "status": outcome.final_status.value,
        "new_state": outcome.new_invoice_state,
        "asp_reference_id": outcome.asp_reference_id,
        "peppol_message_id": outcome.peppol_message_id,
        "fta_submission_id": outcome.fta_submission_id,
        "asp_provider": asp_provider_name,
    }


# ── Lifecycle hook (email notification on submission) ──
def _notify_submission(inv, outcome, asp_provider_name):
    """Fire-and-forget email notification after ASP submission."""
    try:
        from app.services.lifecycle_hooks import after_submission
        if outcome.final_status.value in ("ACCEPTED", "PENDING"):
            after_submission(
                invoice_number=inv.invoice_number,
                submission_id=outcome.asp_reference_id or "",
                amount=str(inv.total_amount),
                date_str=str(inv.invoice_date),
                buyer_name=getattr(inv, "buyer_name", ""),
                tenant_email=None,  # Set from tenant config in production
            )
    except Exception:
        pass  # Never let notification failures block submission


def _to_detail(inv: Invoice) -> InvoiceDetail:
    return InvoiceDetail(
        id=inv.id, invoice_number=inv.invoice_number, invoice_uuid=inv.invoice_uuid,
        document_type_code=inv.document_type_code, invoice_date=inv.invoice_date,
        due_date=inv.due_date, currency_code=inv.currency_code,
        subtotal=inv.subtotal, total_vat=inv.total_vat, total_amount=inv.total_amount,
        buyer_name=inv.buyer_name, buyer_trn=inv.buyer_trn, state=inv.state,
        source_type=inv.source_type, ocr_confidence=inv.ocr_confidence,
        qr_code_data=inv.qr_code_data, crypto_stamp=inv.crypto_stamp,
        processing_started_at=inv.processing_started_at,
        processing_completed_at=inv.processing_completed_at,
        created_at=inv.created_at, updated_at=inv.updated_at,
        vendor_name=inv.vendor.name if inv.vendor else None,
        lines=[l for l in inv.lines],
        validation_results=[v for v in inv.validation_results],
        state_history=[s for s in inv.state_history],
    )


# ================================================================
# BULK CSV UPLOAD — Sandbox (stateless)
# ================================================================

@router.post("/upload/csv",
             tags=["Bulk Upload"],
             summary="Upload CSV for bulk validation",
             description="Parse a CSV file and validate all invoices against 140+ PINT-AE rules. "
                         "Supports flexible column aliases for common ERP export formats. "
                         "No database persistence — stateless like the sandbox.")
async def upload_csv_validate(request: Request):
    """
    Upload CSV content for bulk invoice validation.
    Accepts raw CSV in request body (Content-Type: text/csv).
    Also accepts JSON with {"csv": "..."} for API testing.
    """
    from app.services.csv_upload import parse_csv
    from app.services.validation_engine_v2 import (
        InvoiceData, Address, LineData, ItemInfo, PriceDetails, LineVATInfo,
        PINTAEValidator,
    )
    from datetime import date as _date

    content_type = request.headers.get("content-type", "")
    body = await request.body()

    if "text/csv" in content_type or "text/plain" in content_type:
        csv_text = body.decode("utf-8")
    elif "application/json" in content_type:
        import json
        data = json.loads(body)
        csv_text = data.get("csv", "")
        if not csv_text:
            raise HTTPException(400, "JSON body must contain 'csv' field with CSV content")
    else:
        # Try to parse as CSV regardless
        csv_text = body.decode("utf-8")

    delimiter = "\t" if "\t" in csv_text.split("\n")[0] else ","
    parse_result = parse_csv(csv_text, delimiter=delimiter)

    if parse_result.row_errors and not parse_result.invoices:
        return {
            "status": "error",
            "total_rows": parse_result.total_rows,
            "errors": [{"row": e.row_number, "field": e.field, "message": e.message, "value": e.value}
                       for e in parse_result.row_errors],
            "detected_columns": parse_result.detected_columns,
            "unmapped_columns": parse_result.unmapped_columns,
        }

    # Validate each parsed invoice through the engine
    validation_results = []
    passed_count = 0

    for inv_parsed in parse_result.invoices:
        if not inv_parsed.is_valid:
            validation_results.append({
                "invoice_number": inv_parsed.data.get("invoice_number", "?"),
                "row": inv_parsed.row_number,
                "parse_errors": [{"field": e.field, "message": e.message} for e in inv_parsed.errors],
                "validation": None,
            })
            continue

        # Convert parsed dict → SandboxValidationRequest → engine
        try:
            sandbox_req = SandboxValidationRequest(**inv_parsed.data)
            sandbox_resp = await validate_sandbox(sandbox_req)
            validation_results.append({
                "invoice_number": inv_parsed.data["invoice_number"],
                "row": inv_parsed.row_number,
                "parse_errors": [],
                "validation": sandbox_resp,
            })
            if sandbox_resp.passed:
                passed_count += 1
        except Exception as e:
            validation_results.append({
                "invoice_number": inv_parsed.data.get("invoice_number", "?"),
                "row": inv_parsed.row_number,
                "parse_errors": [{"field": "validation", "message": str(e)}],
                "validation": None,
            })

    total = len(parse_result.invoices)
    failed_count = total - passed_count

    # Lifecycle hook: batch completion notification
    try:
        from app.services.lifecycle_hooks import after_batch
        after_batch(total, passed_count, failed_count, "sync")
    except Exception:
        pass

    return {
        "status": "completed",
        "total_rows": parse_result.total_rows,
        "invoices_found": total,
        "passed": passed_count,
        "failed": failed_count,
        "pass_rate": round((passed_count / total * 100) if total > 0 else 0, 1),
        "detected_columns": parse_result.detected_columns,
        "unmapped_columns": parse_result.unmapped_columns,
        "warnings": [w for inv in parse_result.invoices for w in inv.warnings],
        "results": validation_results,
    }


@router.get("/upload/template",
            tags=["Bulk Upload"],
            summary="Download CSV template",
            description="Get a sample CSV template with all supported columns and example data.")
async def download_csv_template():
    """Return a CSV template for bulk upload."""
    from app.services.csv_upload import generate_template_csv, TEMPLATE_HEADERS
    from fastapi.responses import Response

    csv_content = generate_template_csv()
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=aarama-invoice-template.csv"},
    )


# ================================================================
# ERP CONNECTORS
# ================================================================

@router.get("/erp/providers",
            tags=["ERP Connectors"],
            summary="List supported ERP providers",
            description="Returns metadata for all supported ERP systems including required credentials.")
async def list_erp_providers():
    """List all supported ERP providers."""
    from app.services.erp.registry import supported_providers
    return {"providers": supported_providers()}


@router.post("/erp/test",
             tags=["ERP Connectors"],
             summary="Test ERP connection",
             description="Verify connectivity to an ERP system without syncing data.")
async def test_erp_connection(body: dict):
    """Test ERP connection with provided credentials."""
    from app.services.erp import ERPCredentials, ERPProvider
    from app.services.erp.registry import check_connection as test_connection

    provider_str = body.get("provider", "")
    try:
        provider = ERPProvider(provider_str)
    except ValueError:
        raise HTTPException(400, f"Unknown provider: {provider_str}. "
                           f"Valid: zoho_books, tally_prime, sap_b1")

    creds = ERPCredentials(
        provider=provider,
        tenant_id=body.get("tenant_id", "dev"),
        client_id=body.get("client_id", ""),
        client_secret=body.get("client_secret", ""),
        refresh_token=body.get("refresh_token", ""),
        access_token=body.get("access_token", ""),
        api_key=body.get("api_key", ""),
        api_secret=body.get("api_secret", ""),
        base_url=body.get("base_url", ""),
        organization_id=body.get("organization_id", ""),
        tally_host=body.get("tally_host", "localhost"),
        tally_port=body.get("tally_port", 9000),
        company_name=body.get("company_name", ""),
    )

    result = test_connection(creds)
    return result


@router.post("/erp/map",
             tags=["ERP Connectors"],
             summary="Map ERP invoice to Aarama format",
             description="Convert a raw ERP invoice payload to Aarama's validation format. "
                         "Useful for testing field mappings before full sync.")
async def map_erp_invoice(body: dict):
    """Map a single raw ERP invoice to Aarama format and optionally validate."""
    from app.services.erp import ERPCredentials, ERPProvider
    from app.services.erp.registry import map_single

    provider_str = body.get("provider", "")
    try:
        provider = ERPProvider(provider_str)
    except ValueError:
        raise HTTPException(400, f"Unknown provider: {provider_str}")

    raw_data = body.get("invoice_data") or body.get("raw_data")
    if not raw_data:
        raise HTTPException(400, "Missing 'invoice_data' or 'raw_data' field")

    creds = ERPCredentials(
        provider=provider,
        tenant_id=body.get("tenant_id", "dev"),
        company_name=body.get("company_name", ""),
        organization_id=body.get("organization_id", ""),
    )

    mapping = map_single(creds, raw_data)

    result = {
        "erp_id": mapping.erp_id,
        "erp_number": mapping.erp_number,
        "is_valid": mapping.is_valid,
        "invoice_data": mapping.invoice_data,
        "warnings": mapping.warnings,
        "errors": mapping.errors,
        "field_count": len(mapping.fields),
        "low_confidence_fields": [
            {"field": f.aarama_field, "erp_field": f.erp_field,
             "confidence": f.confidence, "note": f.note}
            for f in mapping.low_confidence_fields
        ],
    }

    # Optionally validate the mapped invoice
    if body.get("validate", False) and mapping.is_valid:
        try:
            sandbox_req = SandboxValidationRequest(**mapping.invoice_data)
            validation = await validate_sandbox(sandbox_req)
            result["validation"] = validation
        except Exception as e:
            result["validation_error"] = str(e)

    return result


# ================================================================
# COMPLIANCE REPORTS
# ================================================================

@router.post("/reports/invoice-register",
             tags=["Compliance Reports"],
             summary="Generate FTA Invoice Register",
             description="Generate invoice register per Ministerial Decision 243. "
                         "Accepts array of invoices, returns structured report + CSV download option.")
async def generate_invoice_register_endpoint(body: dict):
    """Generate FTA Invoice Register from invoice data."""
    from app.services.compliance_reports import (
        generate_invoice_register, register_to_csv,
    )

    invoices = body.get("invoices", [])
    if not invoices:
        raise HTTPException(400, "Missing 'invoices' array")

    register = generate_invoice_register(
        invoices=invoices,
        tenant_name=body.get("tenant_name", ""),
        tenant_trn=body.get("tenant_trn", ""),
    )

    result = {
        "report_type": register.meta.report_type,
        "total_records": register.meta.total_records,
        "total_taxable": str(register.total_taxable),
        "total_vat": str(register.total_vat),
        "total_amount": str(register.total_amount),
        "count_by_type": register.count_by_type,
        "count_by_vat_category": register.count_by_vat_category,
        "count_by_status": register.count_by_status,
        "entries": [
            {
                "invoice_number": e.invoice_number,
                "invoice_date": e.invoice_date,
                "document_type": e.document_type,
                "buyer_name": e.buyer_name,
                "buyer_trn": e.buyer_trn,
                "taxable_amount": str(e.taxable_amount),
                "vat_amount": str(e.vat_amount),
                "total_amount": str(e.total_amount),
                "vat_category": e.vat_category,
                "validation_status": e.validation_status,
            }
            for e in register.entries
        ],
    }

    if body.get("format") == "csv":
        from fastapi.responses import Response
        csv_content = register_to_csv(register)
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=fta-invoice-register.csv"},
        )

    return result


@router.post("/reports/vat-return",
             tags=["Compliance Reports"],
             summary="Generate VAT Return Summary",
             description="Generate UAE VAT Return Form 201 summary from sales invoices.")
async def generate_vat_return_endpoint(body: dict):
    """Generate VAT Return Summary."""
    from app.services.compliance_reports import (
        generate_vat_return, vat_return_to_csv,
    )
    from decimal import Decimal

    invoices = body.get("invoices", [])
    if not invoices:
        raise HTTPException(400, "Missing 'invoices' array")

    summary = generate_vat_return(
        invoices=invoices,
        tenant_name=body.get("tenant_name", ""),
        tenant_trn=body.get("tenant_trn", ""),
        input_vat=Decimal(str(body.get("input_vat", "0"))),
    )

    result = {
        "report_type": summary.meta.report_type,
        "total_output_vat": str(summary.total_output_vat),
        "total_input_vat": str(summary.total_input_vat),
        "net_vat_due": str(summary.net_vat_due),
        "total_supplies": str(summary.total_supplies),
        "boxes": [
            {
                "box": b.box_number,
                "description": b.description,
                "amount": str(b.amount),
                "vat": str(b.vat),
                "invoice_count": b.invoice_count,
            }
            for b in summary.boxes
        ],
    }

    if body.get("format") == "csv":
        from fastapi.responses import Response
        csv_content = vat_return_to_csv(summary)
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=vat-return-summary.csv"},
        )

    return result


@router.post("/reports/scorecard",
             tags=["Compliance Reports"],
             summary="Generate Compliance Scorecard",
             description="Compliance health: pass rates, penalty exposure, trends, top failures.")
async def generate_scorecard_endpoint(body: dict):
    """Generate compliance scorecard."""
    from app.services.compliance_reports import generate_scorecard

    invoices = body.get("invoices", [])
    sc = generate_scorecard(
        invoices=invoices,
        tenant_name=body.get("tenant_name", ""),
        tenant_trn=body.get("tenant_trn", ""),
        previous_pass_rate=float(body.get("previous_pass_rate", 0)),
    )

    return {
        "report_type": sc.meta.report_type,
        "total_invoices": sc.total_invoices,
        "validated": sc.validated,
        "passed": sc.passed,
        "failed": sc.failed,
        "pass_rate": sc.pass_rate,
        "submission_rate": sc.submission_rate,
        "compliance_level": sc.compliance_level,
        "trend_direction": sc.trend_direction,
        "estimated_penalty": str(sc.estimated_penalty),
        "penalty_breakdown": sc.penalty_breakdown,
        "top_failures": sc.top_failures,
    }
