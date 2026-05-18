"""
Dashboard, Vendors, Exceptions, Analytics, Audit — API Endpoints
"""
import uuid
from decimal import Decimal
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, case, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.auth import AuthContext, require_auth
from app.models import (
    Invoice, Vendor, Exception_, AuditLog,
    ValidationResult, InvoiceStateHistory,
)
from app.schemas.schemas import (
    DashboardSummary, DashboardKPI,
    VendorCreate, VendorResponse, PaginatedResponse,
    ExceptionResponse, ExceptionResolve,
    AnalyticsSummary, AuditLogResponse,
)


# ============================================================
# DASHBOARD
# ============================================================
dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@dashboard_router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(
    db: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_auth),
):
    """KPIs, charts data, recent activity for the dashboard."""
    t = auth.tenant_id

    # Invoice counts by state
    state_q = await db.execute(
        select(Invoice.state, func.count())
        .where(Invoice.tenant_id == t)
        .group_by(Invoice.state)
    )
    by_state = {row[0]: row[1] for row in state_q.all()}
    total = sum(by_state.values())
    accepted = by_state.get("ACCEPTED", 0)
    exceptions = by_state.get("EXCEPTION", 0)
    rejected = by_state.get("REJECTED", 0)

    # Total value
    val_q = await db.execute(
        select(func.coalesce(func.sum(Invoice.total_amount), 0))
        .where(Invoice.tenant_id == t)
    )
    total_value = val_q.scalar() or Decimal("0")

    # Pass rate
    pass_rate = round((accepted / total * 100) if total > 0 else 0, 1)

    # Top failed rules
    failed_q = await db.execute(
        select(ValidationResult.rule_id, func.count())
        .join(Invoice, Invoice.id == ValidationResult.invoice_id)
        .where(and_(Invoice.tenant_id == t, ValidationResult.passed == False))
        .group_by(ValidationResult.rule_id)
        .order_by(func.count().desc())
        .limit(5)
    )
    top_failed = [{"rule_id": r[0], "count": r[1]} for r in failed_q.all()]

    # Daily volume (last 30 days)
    daily_q = await db.execute(
        select(Invoice.invoice_date, func.count())
        .where(Invoice.tenant_id == t)
        .group_by(Invoice.invoice_date)
        .order_by(Invoice.invoice_date.desc())
        .limit(30)
    )
    daily_volume = [{"date": str(r[0]), "count": r[1]} for r in daily_q.all()]

    # Recent audit activity
    recent_q = await db.execute(
        select(AuditLog)
        .where(AuditLog.tenant_id == t)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
    )
    recent = [{"action": a.action, "entity_type": a.entity_type,
               "actor_label": a.actor_label, "created_at": str(a.created_at)}
              for a in recent_q.scalars().all()]

    return DashboardSummary(
        kpis=DashboardKPI(
            total_invoices=total, accepted=accepted, exceptions=exceptions,
            rejected=rejected, pass_rate=pass_rate, total_value=total_value,
        ),
        invoices_by_state=by_state,
        daily_volume=daily_volume,
        top_failed_rules=top_failed,
        recent_activity=recent,
    )


# ============================================================
# VENDORS
# ============================================================
vendor_router = APIRouter(prefix="/vendors", tags=["Vendors"])


@vendor_router.get("", response_model=PaginatedResponse)
async def list_vendors(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    base = select(Vendor).where(and_(Vendor.tenant_id == auth.tenant_id, Vendor.is_active == True))
    if search:
        base = base.where(Vendor.name.ilike(f"%{search}%"))

    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0
    offset = (page - 1) * page_size

    rows = await db.execute(base.order_by(Vendor.name).offset(offset).limit(page_size))
    vendors = rows.scalars().all()
    items = [VendorResponse.model_validate(v).model_dump() for v in vendors]
    pages = (total + page_size - 1) // page_size
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)


@vendor_router.get("/{vendor_id}", response_model=VendorResponse)
async def get_vendor(
    vendor_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_auth),
):
    result = await db.execute(
        select(Vendor).where(and_(Vendor.id == vendor_id, Vendor.tenant_id == auth.tenant_id))
    )
    vendor = result.scalar_one_or_none()
    if not vendor:
        raise HTTPException(404, "Vendor not found")
    return VendorResponse.model_validate(vendor)


@vendor_router.post("", response_model=VendorResponse, status_code=201)
async def create_vendor(
    body: VendorCreate,
    db: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_auth),
):
    vendor = Vendor(tenant_id=auth.tenant_id, **body.model_dump())
    db.add(vendor)
    await db.flush()
    return VendorResponse.model_validate(vendor)


# ============================================================
# EXCEPTIONS
# ============================================================
exception_router = APIRouter(prefix="/exceptions", tags=["Exceptions"])


@exception_router.get("", response_model=PaginatedResponse)
async def list_exceptions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    priority: str | None = None,
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    base = (
        select(Exception_)
        .join(Invoice, Invoice.id == Exception_.invoice_id)
        .where(Invoice.tenant_id == auth.tenant_id)
    )
    if status:
        base = base.where(Exception_.status == status)
    if priority:
        base = base.where(Exception_.priority == priority)

    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0
    offset = (page - 1) * page_size

    rows = await db.execute(
        base.options(selectinload(Exception_.invoice).selectinload(Invoice.vendor))
        .order_by(
            case(
                (Exception_.priority == "CRITICAL", 1),
                (Exception_.priority == "HIGH", 2),
                (Exception_.priority == "MEDIUM", 3),
                else_=4
            ),
            Exception_.opened_at.desc()
        )
        .offset(offset).limit(page_size)
    )
    exceptions = rows.scalars().all()
    items = []
    for exc in exceptions:
        inv = exc.invoice
        items.append(ExceptionResponse(
            id=exc.id, invoice_id=exc.invoice_id, exception_type=exc.exception_type,
            agent_action=exc.agent_action, agent_attempts=exc.agent_attempts,
            confidence_score=exc.confidence_score, priority=exc.priority,
            status=exc.status, reviewer_notes=exc.reviewer_notes,
            opened_at=exc.opened_at, resolved_at=exc.resolved_at,
            invoice_number=inv.invoice_number if inv else None,
            vendor_name=inv.vendor.name if inv and inv.vendor else None,
            total_amount=inv.total_amount if inv else None,
        ).model_dump())

    pages = (total + page_size - 1) // page_size
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)


@exception_router.post("/{exception_id}/resolve", response_model=ExceptionResponse)
async def resolve_exception(
    exception_id: uuid.UUID,
    body: ExceptionResolve,
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    # Tenant-scope through the invoice — Exception_ has no direct tenant_id.
    # Without this join, any authenticated user could resolve any tenant's exception.
    result = await db.execute(
        select(Exception_)
        .join(Invoice, Exception_.invoice_id == Invoice.id)
        .options(selectinload(Exception_.invoice).selectinload(Invoice.vendor))
        .where(Exception_.id == exception_id)
        .where(Invoice.tenant_id == auth.tenant_id)
    )
    exc = result.scalar_one_or_none()
    if not exc:
        raise HTTPException(404, "Exception not found")

    if body.action == "APPROVE":
        exc.status = "RESOLVED"
        exc.agent_action = "MANUAL_RESOLVED"
        exc.resolved_at = datetime.utcnow()
        # Move invoice to READY
        exc.invoice.state = "READY"
    elif body.action == "REJECT":
        exc.status = "CLOSED"
        exc.agent_action = "REJECTED"
        exc.resolved_at = datetime.utcnow()
        exc.invoice.state = "REJECTED"
    elif body.action == "ESCALATE":
        exc.status = "IN_PROGRESS"
        exc.priority = "CRITICAL"

    if body.notes:
        exc.reviewer_notes = body.notes

    await db.flush()
    inv = exc.invoice
    return ExceptionResponse(
        id=exc.id, invoice_id=exc.invoice_id, exception_type=exc.exception_type,
        agent_action=exc.agent_action, agent_attempts=exc.agent_attempts,
        confidence_score=exc.confidence_score, priority=exc.priority,
        status=exc.status, reviewer_notes=exc.reviewer_notes,
        opened_at=exc.opened_at, resolved_at=exc.resolved_at,
        invoice_number=inv.invoice_number if inv else None,
        vendor_name=inv.vendor.name if inv and inv.vendor else None,
        total_amount=inv.total_amount if inv else None,
    )


@exception_router.post("/{exception_id}/ai-resolve")
async def ai_resolve_exception(
    exception_id: uuid.UUID,
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """
    Run AI exception resolver on a specific exception.
    Phase 1: Deterministic fixes (TRN, arithmetic, VAT, address, UOM) — instant
    Phase 2: LLM analysis via Groq (default) or Anthropic (fallback) — ~1-3s
    """
    from app.services.ai_exception_resolver import (
        analyze_exceptions_async, apply_auto_fixes, build_exception_update,
        build_context_from_orm,
    )
    from app.services.llm_provider import get_llm_client

    # Tenant-scope through the invoice — Exception_ has no direct tenant_id.
    # Without this join, any authenticated user could trigger AI resolution
    # against any tenant's exception, leaking financial data to the LLM.
    result = await db.execute(
        select(Exception_)
        .join(Invoice, Exception_.invoice_id == Invoice.id)
        .options(
            selectinload(Exception_.invoice)
            .selectinload(Invoice.lines)
        )
        .where(Exception_.id == exception_id)
        .where(Invoice.tenant_id == auth.tenant_id)
    )
    exc = result.scalar_one_or_none()
    if not exc:
        raise HTTPException(404, "Exception not found")

    inv = exc.invoice
    if not inv:
        raise HTTPException(404, "Invoice not found for exception")

    # Get failed validation results
    val_results = await db.execute(
        select(ValidationResult)
        .where(ValidationResult.invoice_id == inv.id)
        .where(ValidationResult.passed == False)
    )
    failed_vals = val_results.scalars().all()

    # Build context from ORM
    ctx = build_context_from_orm(inv, failed_vals)

    # Get LLM client (Groq default, Anthropic fallback)
    llm_client = get_llm_client()
    active_client = llm_client if llm_client.is_configured() else None

    # Run async analysis (deterministic + LLM)
    analysis = await analyze_exceptions_async(ctx, llm_client=active_client)

    # Apply auto-fixes to invoice
    fixes = apply_auto_fixes(analysis)
    if fixes:
        if "buyer_trn" in fixes:
            inv.buyer_trn = fixes["buyer_trn"]
        if "total_amount" in fixes:
            inv.total_amount = Decimal(fixes["total_amount"])
        if "total_vat" in fixes:
            inv.total_vat = Decimal(fixes["total_vat"])
        if "document_type_code" in fixes:
            inv.document_type_code = fixes["document_type_code"]
        if "payment_means_code" in fixes:
            inv.payment_means_code = fixes.get("payment_means_code")

    # Update exception record
    update = build_exception_update(analysis)
    exc.agent_action = update["agent_action"]
    exc.agent_attempts = (exc.agent_attempts or 0) + update["agent_attempts"]
    exc.confidence_score = update["confidence_score"]
    exc.resolution_details = update["resolution_details"]
    exc.status = update["status"]
    exc.priority = update["priority"]

    if update["status"] == "RESOLVED":
        exc.resolved_at = datetime.utcnow()
        inv.state = "VALIDATED"  # Re-enter validation pipeline

    await db.flush()

    return {
        "exception_id": str(exc.id),
        "invoice_id": str(inv.id),
        "invoice_number": inv.invoice_number,
        "status": exc.status,
        "agent_action": exc.agent_action,
        "confidence_score": float(exc.confidence_score) if exc.confidence_score else None,
        "auto_fixes_applied": fixes,
        "analysis": {
            "total_failures": analysis.total_failures,
            "auto_fixable": analysis.auto_fixable,
            "needs_review": analysis.needs_review,
            "priority": analysis.priority,
            "estimated_fix_time": analysis.estimated_fix_time,
            "ai_model_used": analysis.ai_model_used,
            "provider_used": analysis.provider_used,
            "latency_ms": analysis.latency_ms,
            "deterministic_count": analysis.deterministic_count,
            "ai_resolved_count": analysis.ai_resolved_count,
            "tokens": {
                "input": analysis.input_tokens,
                "output": analysis.output_tokens,
            },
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
        },
    }


@exception_router.get("/ai-status")
async def ai_resolver_status():
    """Check AI resolver configuration and provider status."""
    from app.services.llm_provider import get_llm_client
    client = get_llm_client()
    return {
        "configured": client.is_configured(),
        "stats": client.stats,
    }


# ============================================================
# ANALYTICS
# ============================================================
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])


@analytics_router.get("", response_model=AnalyticsSummary)
async def get_analytics(
    db: AsyncSession = Depends(get_db),
    auth: AuthContext = Depends(require_auth),
):
    t = auth.tenant_id

    # Status distribution
    state_q = await db.execute(
        select(Invoice.state, func.count())
        .where(Invoice.tenant_id == t)
        .group_by(Invoice.state)
    )
    status_dist = {r[0]: r[1] for r in state_q.all()}

    # Top vendors by invoice count
    vendor_q = await db.execute(
        select(Vendor.name, func.count(Invoice.id), Vendor.performance_score)
        .outerjoin(Invoice, and_(Invoice.vendor_id == Vendor.id, Invoice.tenant_id == t))
        .where(Vendor.tenant_id == t)
        .group_by(Vendor.id)
        .order_by(func.count(Invoice.id).desc())
        .limit(10)
    )
    top_vendors = [{"name": r[0], "invoice_count": r[1], "score": float(r[2])} for r in vendor_q.all()]

    # VAT summary
    vat_q = await db.execute(
        select(
            func.coalesce(func.sum(Invoice.subtotal), 0),
            func.coalesce(func.sum(Invoice.total_vat), 0),
            func.coalesce(func.sum(Invoice.total_amount), 0),
        ).where(Invoice.tenant_id == t)
    )
    vat_row = vat_q.one()
    vat_summary = {"subtotal": float(vat_row[0]), "total_vat": float(vat_row[1]), "total_amount": float(vat_row[2])}

    return AnalyticsSummary(
        status_distribution=status_dist,
        top_vendors=top_vendors,
        vat_summary=vat_summary,
    )


# ============================================================
# AUDIT LOG
# ============================================================
audit_router = APIRouter(prefix="/audit", tags=["Audit Trail"])


@audit_router.get("", response_model=PaginatedResponse)
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    entity_type: str | None = None,
    action: str | None = None,
    severity: str | None = None,
    search: str | None = None,
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    base = select(AuditLog).where(AuditLog.tenant_id == auth.tenant_id)
    if entity_type:
        base = base.where(AuditLog.entity_type == entity_type)
    if action:
        base = base.where(AuditLog.action == action)
    if search:
        base = base.where(AuditLog.actor_label.ilike(f"%{search}%"))

    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0
    offset = (page - 1) * page_size

    rows = await db.execute(base.order_by(AuditLog.created_at.desc()).offset(offset).limit(page_size))
    logs = rows.scalars().all()
    items = [AuditLogResponse.model_validate(l).model_dump() for l in logs]
    pages = (total + page_size - 1) // page_size
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)


@audit_router.get("/export",
    summary="Export audit logs",
    description="Download audit log as CSV or JSON file. Max 10,000 records per export.",
    tags=["Audit Trail"],
)
async def export_audit_logs(
    format: str = Query("csv", pattern="^(csv|json)$"),
    entity_type: str | None = None,
    action: str | None = None,
    severity: str | None = None,
    date_from: str | None = Query(None, description="ISO date: 2026-01-01"),
    date_to: str | None = Query(None, description="ISO date: 2026-02-28"),
    limit: int = Query(5000, ge=1, le=10000),
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime, timezone
    from fastapi.responses import StreamingResponse
    import csv
    import json
    import io

    base = select(AuditLog).where(AuditLog.tenant_id == auth.tenant_id)
    if entity_type:
        base = base.where(AuditLog.entity_type == entity_type)
    if action:
        base = base.where(AuditLog.action == action)
    if date_from:
        try:
            base = base.where(AuditLog.created_at >= datetime.fromisoformat(date_from))
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to).replace(hour=23, minute=59, second=59)
            base = base.where(AuditLog.created_at <= dt_to)
        except ValueError:
            pass

    rows = await db.execute(base.order_by(AuditLog.created_at.desc()).limit(limit))
    logs = rows.scalars().all()

    # Serialize
    records = []
    for l in logs:
        rec = {
            "id": str(l.id),
            "timestamp": l.created_at.isoformat() if l.created_at else "",
            "action": l.action or "",
            "entity_type": l.entity_type or "",
            "entity_id": str(l.entity_id) if l.entity_id else "",
            "actor_type": l.actor_type or "",
            "actor_id": str(l.actor_id) if l.actor_id else "",
            "actor_label": l.actor_label or "",
            "old_state": l.old_state or "",
            "new_state": l.new_state or "",
            "details": json.dumps(l.details) if isinstance(l.details, dict) else str(l.details or ""),
            "ip_address": l.ip_address or "",
        }
        records.append(rec)

    now_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    if format == "json":
        content = json.dumps({"exported_at": now_str, "count": len(records), "logs": records}, indent=2, default=str)
        return StreamingResponse(
            io.BytesIO(content.encode()),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=aarama_audit_{now_str}.json"},
        )

    # CSV
    output = io.StringIO()
    if records:
        writer = csv.DictWriter(output, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    csv_bytes = output.getvalue().encode("utf-8-sig")  # BOM for Excel compat

    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=aarama_audit_{now_str}.csv"},
    )
