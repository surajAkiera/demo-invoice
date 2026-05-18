"""
AI Exception Resolver — API Router
Aarama E-Invoicing Platform · Session 11

Endpoints:
  POST /ai/resolve          — Stateless AI resolution (no DB, no auth)
  POST /ai/resolve/bulk     — Batch resolution (up to 20 invoices)
  POST /ai/resolve/demo     — Pre-built demo with sample failures
  GET  /ai/status           — LLM provider health check
  GET  /ai/models           — Available models and current config
"""
from __future__ import annotations

import time
from decimal import Decimal, InvalidOperation
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from app.services.ai_exception_resolver import (
    analyze_exceptions, analyze_exceptions_async,
    apply_auto_fixes, InvoiceContext, FailedRule,
    ResolutionAction, Confidence,
)
from app.services.llm_provider import (
    get_llm_client, ResilientLLMClient, LLMConfig, reset_llm_client,
)

router = APIRouter(prefix="/ai", tags=["AI Exception Resolver"])


# ═══════════════════════════════════════════════════════════
# REQUEST / RESPONSE SCHEMAS
# ═══════════════════════════════════════════════════════════

class AIFailedRule(BaseModel):
    """A single validation rule failure to resolve."""
    rule_id: str = Field(..., description="Rule ID, e.g. IBR-132-AE")
    rule_name: str = Field("", description="Human-readable rule name")
    category: str = Field("PINT-AE", description="PINT, PINT-AE, ALIGNED, CODELISTS, FTA")
    severity: str = Field("FATAL", description="FATAL, ERROR, WARNING, CONDITIONAL")
    error_message: str = Field(..., description="What failed")
    field_path: str = Field("", description="e.g. buyer_trn, lines[2].vat_rate")
    expected_value: str = Field("", description="What the rule expected")
    actual_value: str = Field("", description="What was found")


class AILineItem(BaseModel):
    description: str = ""
    quantity: str = "1"
    unit_price: str = "0"
    vat_rate: str = "5"
    vat_category: str = "S"
    item_code: str = ""
    uom: str = "EA"


class AIAddress(BaseModel):
    line1: str = ""
    city: str = ""
    subdivision: str = ""
    country_code: str = ""


class AIResolveRequest(BaseModel):
    """Stateless AI resolution request — no DB needed."""
    invoice_number: str = Field(..., description="Invoice number")
    document_type_code: str = Field("380", description="380=invoice, 381=credit, 383=debit, 389=self-billing")
    invoice_date: str = Field("2026-02-15", description="YYYY-MM-DD")
    currency_code: str = Field("AED")
    seller_trn: str = Field("", description="Seller Tax Registration Number")
    buyer_trn: str = Field("", description="Buyer Tax Registration Number")
    seller_name: str = Field("")
    buyer_name: str = Field("")
    subtotal: str = Field("0", description="Net amount before VAT")
    total_vat: str = Field("0", description="Total VAT amount")
    total_amount: str = Field("0", description="Total including VAT")
    vat_rate: str = Field("5", description="Default VAT rate %")
    exchange_rate: Optional[str] = Field(None, description="Exchange rate to AED (for non-AED)")
    payment_means_code: str = Field("", description="UNECE 4461 payment code")
    due_date: str = Field("", description="Payment due date YYYY-MM-DD")
    seller_address: Optional[AIAddress] = None
    buyer_address: Optional[AIAddress] = None
    lines: list[AILineItem] = Field(default_factory=list)
    failed_rules: list[AIFailedRule] = Field(..., min_length=1, description="Validation failures to resolve")
    use_ai: bool = Field(True, description="Enable LLM analysis for non-deterministic failures")

    model_config = {"json_schema_extra": {"examples": [{
        "invoice_number": "INV-2026-0042",
        "document_type_code": "380",
        "invoice_date": "2026-02-15",
        "currency_code": "AED",
        "seller_trn": "100-234-567-890-003",
        "buyer_trn": "100987654321003",
        "seller_name": "Gulf Trading LLC",
        "buyer_name": "Acme Import Co",
        "subtotal": "10000.00",
        "total_vat": "500.00",
        "total_amount": "10500.00",
        "failed_rules": [
            {
                "rule_id": "IBR-132-AE",
                "error_message": "Seller TRN contains formatting characters",
                "field_path": "seller_trn",
                "actual_value": "100-234-567-890-003",
            },
        ],
    }]}}


class AIResolutionResult(BaseModel):
    rule_id: str
    action: str
    confidence: str
    diagnosis: str
    suggested_fix: str
    fix_field: str = ""
    fix_value: str = ""
    reasoning: str = ""


class AIResolveResponse(BaseModel):
    invoice_number: str
    total_failures: int
    auto_fixable: int
    needs_review: int
    priority: str
    estimated_fix_time: str
    confidence_score: float
    summary: str
    deterministic_count: int
    ai_resolved_count: int
    auto_fixes: dict = Field(default_factory=dict, description="HIGH-confidence fixes ready to apply")
    resolutions: list[AIResolutionResult]
    ai_model_used: str = ""
    provider_used: str = ""
    latency_ms: float = 0.0
    tokens: dict = Field(default_factory=dict)


class AIBulkResolveRequest(BaseModel):
    """Batch resolution for multiple invoices."""
    invoices: list[AIResolveRequest] = Field(..., min_length=1, max_length=20)


class AIBulkResolveResponse(BaseModel):
    total_invoices: int
    total_failures: int
    total_auto_fixable: int
    total_needs_review: int
    total_latency_ms: float
    results: list[AIResolveResponse]


class AIProviderStatus(BaseModel):
    configured: bool
    primary_provider: str
    primary_model: str
    primary_configured: bool
    fallback_provider: Optional[str] = None
    fallback_configured: bool = False
    stats: dict = Field(default_factory=dict)


class AIModelInfo(BaseModel):
    provider: str
    model: str
    type: str  # "primary" or "fallback"
    configured: bool


# ═══════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════

def _safe_decimal(val: str, default: str = "0") -> Decimal:
    try:
        return Decimal(val)
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


def _request_to_context(req: AIResolveRequest, idx: int = 0) -> InvoiceContext:
    """Convert Pydantic request to InvoiceContext dataclass."""
    failed_rules = [
        FailedRule(
            rule_id=r.rule_id,
            rule_name=r.rule_name or r.rule_id,
            category=r.category,
            severity=r.severity,
            error_message=r.error_message,
            field_path=r.field_path,
            expected_value=r.expected_value,
            actual_value=r.actual_value,
        )
        for r in req.failed_rules
    ]

    lines = [
        {
            "description": ln.description,
            "quantity": ln.quantity,
            "unit_price": ln.unit_price,
            "vat_rate": ln.vat_rate,
            "vat_category": ln.vat_category,
            "item_code": ln.item_code,
            "uom": ln.uom,
        }
        for ln in req.lines
    ]

    return InvoiceContext(
        invoice_id=f"sandbox-{idx:04d}",
        invoice_number=req.invoice_number,
        document_type_code=req.document_type_code,
        invoice_date=req.invoice_date,
        currency_code=req.currency_code,
        seller_trn=req.seller_trn,
        buyer_trn=req.buyer_trn,
        seller_name=req.seller_name,
        buyer_name=req.buyer_name,
        subtotal=_safe_decimal(req.subtotal),
        total_vat=_safe_decimal(req.total_vat),
        total_amount=_safe_decimal(req.total_amount),
        vat_rate=_safe_decimal(req.vat_rate, "5"),
        exchange_rate=_safe_decimal(req.exchange_rate) if req.exchange_rate else None,
        payment_means_code=req.payment_means_code,
        due_date=req.due_date,
        seller_address=req.seller_address.model_dump() if req.seller_address else {},
        buyer_address=req.buyer_address.model_dump() if req.buyer_address else {},
        lines=lines,
        failed_rules=failed_rules,
    )


def _analysis_to_response(analysis) -> AIResolveResponse:
    """Convert ExceptionAnalysis dataclass to Pydantic response."""
    auto_fixes = apply_auto_fixes(analysis)
    return AIResolveResponse(
        invoice_number=analysis.invoice_number,
        total_failures=analysis.total_failures,
        auto_fixable=analysis.auto_fixable,
        needs_review=analysis.needs_review,
        priority=analysis.priority,
        estimated_fix_time=analysis.estimated_fix_time,
        confidence_score=analysis.confidence_score,
        summary=analysis.summary,
        deterministic_count=analysis.deterministic_count,
        ai_resolved_count=analysis.ai_resolved_count,
        auto_fixes=auto_fixes,
        resolutions=[
            AIResolutionResult(
                rule_id=r.rule_id,
                action=r.action.value,
                confidence=r.confidence.value,
                diagnosis=r.diagnosis,
                suggested_fix=r.suggested_fix,
                fix_field=r.fix_field,
                fix_value=r.fix_value,
                reasoning=r.reasoning,
            )
            for r in analysis.resolutions
        ],
        ai_model_used=analysis.ai_model_used,
        provider_used=analysis.provider_used,
        latency_ms=analysis.latency_ms,
        tokens={"input": analysis.input_tokens, "output": analysis.output_tokens},
    )


# ═══════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════

@router.post("/resolve", response_model=AIResolveResponse,
             summary="AI-powered exception resolution (stateless)",
             description=(
                 "Submit invoice data with validation failures and get AI-powered resolution suggestions. "
                 "Phase 1: Deterministic pattern-matching resolves ~60% of common failures instantly. "
                 "Phase 2: LLM analysis (Groq default, Anthropic fallback) handles ambiguous/complex failures. "
                 "No database or authentication required — perfect for sandbox testing and integrations."
             ))
async def resolve_exceptions(body: AIResolveRequest):
    ctx = _request_to_context(body)

    if body.use_ai:
        client = get_llm_client()
        active_client = client if client.is_configured() else None
        analysis = await analyze_exceptions_async(ctx, llm_client=active_client)
    else:
        # Deterministic only — no LLM calls
        analysis = analyze_exceptions(ctx, ai_call=None)

    return _analysis_to_response(analysis)


@router.post("/resolve/bulk", response_model=AIBulkResolveResponse,
             summary="Batch AI resolution (up to 20 invoices)",
             description="Resolve validation failures for multiple invoices in one call.")
async def resolve_exceptions_bulk(body: AIBulkResolveRequest):
    client = get_llm_client()
    active_client = client if client.is_configured() else None

    results = []
    total_latency = 0.0
    total_failures = 0
    total_auto = 0
    total_review = 0

    for i, req in enumerate(body.invoices):
        ctx = _request_to_context(req, idx=i)
        if req.use_ai and active_client:
            analysis = await analyze_exceptions_async(ctx, llm_client=active_client)
        else:
            analysis = analyze_exceptions(ctx, ai_call=None)

        resp = _analysis_to_response(analysis)
        results.append(resp)
        total_latency += resp.latency_ms
        total_failures += resp.total_failures
        total_auto += resp.auto_fixable
        total_review += resp.needs_review

    return AIBulkResolveResponse(
        total_invoices=len(results),
        total_failures=total_failures,
        total_auto_fixable=total_auto,
        total_needs_review=total_review,
        total_latency_ms=round(total_latency, 1),
        results=results,
    )


# ── Demo Scenarios ──────────────────────────────────────────

DEMO_SCENARIOS = {
    "trn_formatting": {
        "name": "TRN Formatting Errors",
        "description": "Seller and buyer TRNs with dashes/spaces — auto-fixed instantly",
        "request": AIResolveRequest(
            invoice_number="DEMO-TRN-001",
            seller_trn="100-234-567-890-003",
            buyer_trn="TRN: 100 987 654 321 003",
            seller_name="Gulf Trading LLC",
            buyer_name="Acme Import Co",
            subtotal="10000.00", total_vat="500.00", total_amount="10500.00",
            failed_rules=[
                AIFailedRule(rule_id="IBR-132-AE", error_message="Seller TRN has invalid format",
                             field_path="seller_trn", actual_value="100-234-567-890-003"),
                AIFailedRule(rule_id="IBR-133-AE", error_message="Buyer TRN has invalid format",
                             field_path="buyer_trn", actual_value="TRN: 100 987 654 321 003"),
            ],
        ),
    },
    "arithmetic_mismatch": {
        "name": "Arithmetic Mismatch",
        "description": "Total doesn't match subtotal + VAT — auto-recalculated",
        "request": AIResolveRequest(
            invoice_number="DEMO-CALC-001",
            seller_trn="100234567890003", buyer_trn="100987654321003",
            seller_name="TechCorp LLC", buyer_name="StartupXYZ",
            subtotal="5000.00", total_vat="250.00", total_amount="5500.00",
            failed_rules=[
                AIFailedRule(rule_id="CALC-TOTAL-INCL",
                             error_message="Total (5500) ≠ Subtotal (5000) + VAT (250)",
                             field_path="total_amount",
                             expected_value="5250.00", actual_value="5500.00"),
            ],
        ),
    },
    "mixed_failures": {
        "name": "Mixed Failures (5 rules)",
        "description": "TRN + arithmetic + missing address + UOM + missing due date — tests all resolver paths",
        "request": AIResolveRequest(
            invoice_number="DEMO-MIX-001",
            document_type_code="380",
            invoice_date="2026-02-20",
            seller_trn="100-234-567-890-003",
            buyer_trn="100987654321003",
            seller_name="Multi-Error Corp",
            buyer_name="Test Buyer LLC",
            subtotal="2000.00", total_vat="100.00", total_amount="2200.00",
            seller_address=AIAddress(line1="Office 301", city="Dubai",
                                     subdivision="DUBAI", country_code="AE"),
            due_date="",
            lines=[
                AILineItem(description="Consulting", quantity="10",
                           unit_price="200", uom="HOURS"),
            ],
            failed_rules=[
                AIFailedRule(rule_id="IBR-132-AE", error_message="Seller TRN format",
                             field_path="seller_trn", actual_value="100-234-567-890-003"),
                AIFailedRule(rule_id="CALC-TOTAL-INCL",
                             error_message="Total mismatch", field_path="total_amount",
                             expected_value="2100.00", actual_value="2200.00"),
                AIFailedRule(rule_id="IBR-143-AE",
                             error_message="Seller subdivision not valid emirate code",
                             field_path="seller_address.subdivision",
                             actual_value="DUBAI"),
                AIFailedRule(rule_id="CL-UOM-001", category="CODELISTS",
                             error_message="UOM 'HOURS' not in UNECE Rec.20",
                             field_path="lines[0].uom", actual_value="HOURS"),
                AIFailedRule(rule_id="IBR-127-AE",
                             error_message="Due date required but missing",
                             field_path="due_date"),
            ],
        ),
    },
    "credit_note": {
        "name": "Credit Note Corrections",
        "description": "Credit note with wrong type code + missing payment means — auto-corrected",
        "request": AIResolveRequest(
            invoice_number="DEMO-CN-001",
            document_type_code="999",
            seller_trn="100234567890003", buyer_trn="100987654321003",
            seller_name="ReturnCorp", buyer_name="Buyer LLC",
            subtotal="-3000.00", total_vat="-150.00", total_amount="-3150.00",
            payment_means_code="",
            failed_rules=[
                AIFailedRule(rule_id="PINT-003",
                             error_message="Invalid document type code 999",
                             field_path="document_type_code", actual_value="999"),
                AIFailedRule(rule_id="IBR-049",
                             error_message="Payment means code required",
                             field_path="payment_means_code"),
            ],
        ),
    },
    "multi_currency": {
        "name": "Multi-Currency Missing Rate",
        "description": "USD invoice without AED exchange rate — AI suggests fix",
        "request": AIResolveRequest(
            invoice_number="DEMO-FX-001",
            currency_code="USD",
            seller_trn="100234567890003", buyer_trn="100987654321003",
            seller_name="US Supplier Inc", buyer_name="UAE Buyer LLC",
            subtotal="8000.00", total_vat="400.00", total_amount="8400.00",
            failed_rules=[
                AIFailedRule(rule_id="PEP-003",
                             error_message="Non-AED currency requires exchange rate",
                             field_path="exchange_rate",
                             actual_value="", expected_value="AED exchange rate"),
            ],
        ),
    },
}


@router.post("/resolve/demo/{scenario}", response_model=AIResolveResponse,
             summary="Run a pre-built demo scenario",
             description="Available scenarios: " + ", ".join(DEMO_SCENARIOS.keys()))
async def resolve_demo(scenario: str):
    if scenario not in DEMO_SCENARIOS:
        raise HTTPException(
            404,
            detail=f"Unknown scenario '{scenario}'. Available: {list(DEMO_SCENARIOS.keys())}",
        )

    demo = DEMO_SCENARIOS[scenario]
    req = demo["request"]
    ctx = _request_to_context(req)

    # Demo always runs deterministic only (no LLM cost)
    analysis = analyze_exceptions(ctx, ai_call=None)
    return _analysis_to_response(analysis)


@router.get("/resolve/demo", summary="List available demo scenarios")
async def list_demo_scenarios():
    return {
        "scenarios": {
            k: {"name": v["name"], "description": v["description"],
                 "failure_count": len(v["request"].failed_rules)}
            for k, v in DEMO_SCENARIOS.items()
        },
    }


@router.get("/status", response_model=AIProviderStatus,
            summary="LLM provider health check",
            description="Check which AI providers are configured and their status.")
async def ai_status():
    client = get_llm_client()
    stats = client.stats
    return AIProviderStatus(
        configured=client.is_configured(),
        primary_provider=stats["primary"],
        primary_model=stats["primary_model"],
        primary_configured=stats["primary_configured"],
        fallback_provider=stats.get("fallback"),
        fallback_configured=stats.get("fallback_configured", False),
        stats=stats,
    )


@router.get("/models", summary="Available models and current configuration")
async def ai_models():
    client = get_llm_client()
    models = [
        AIModelInfo(
            provider=client.primary.provider_name,
            model=client.primary.model_name,
            type="primary",
            configured=client.primary.is_configured(),
        ).model_dump(),
    ]
    if client.fallback:
        models.append(
            AIModelInfo(
                provider=client.fallback.provider_name,
                model=client.fallback.model_name,
                type="fallback",
                configured=client.fallback.is_configured(),
            ).model_dump()
        )

    config = client.config
    return {
        "models": models,
        "config": {
            "provider": config.provider.value,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "timeout": config.timeout,
            "max_retries": config.max_retries,
            "fallback_enabled": config.enable_fallback,
        },
    }


@router.post("/resolve/test-llm", summary="Test LLM connectivity with a simple prompt")
async def test_llm_connectivity():
    """Send a minimal test prompt to verify Groq/Anthropic connectivity."""
    client = get_llm_client()
    if not client.is_configured():
        return {
            "success": False,
            "error": "No LLM provider configured. Set GROQ_API_KEY or ANTHROPIC_API_KEY.",
            "configured": False,
        }

    try:
        t0 = time.monotonic()
        response = await client.acall(
            "You are a test assistant. Respond with valid JSON only.",
            'Respond with: {"status": "ok", "provider": "your_name"}',
        )
        latency = (time.monotonic() - t0) * 1000

        if response.error:
            return {"success": False, "error": response.error, "configured": True}

        return {
            "success": True,
            "provider": response.provider,
            "model": response.model,
            "latency_ms": round(latency, 1),
            "input_tokens": response.input_tokens,
            "output_tokens": response.output_tokens,
            "response_preview": response.text[:200],
        }
    except Exception as e:
        return {"success": False, "error": str(e)[:200], "configured": True}
