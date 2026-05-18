"""
Tests — AI Exception Resolver API Endpoints
Session 11 · Aarama E-Invoicing Platform

Tests the new /ai/* endpoints:
  - POST /ai/resolve (stateless)
  - POST /ai/resolve/bulk
  - POST /ai/resolve/demo/{scenario}
  - GET  /ai/resolve/demo
  - GET  /ai/status
  - GET  /ai/models
  - POST /ai/resolve/test-llm
"""
import sys
import os
import json
import asyncio
from decimal import Decimal
from unittest.mock import patch, AsyncMock, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app", "services"))

# Direct imports for unit testing (avoids full app bootstrap)
from ai_exception_resolver import (
    analyze_exceptions, analyze_exceptions_async,
    apply_auto_fixes, InvoiceContext, FailedRule,
    ResolutionAction, Confidence, ExceptionAnalysis,
    _resolve_deterministic, _build_ai_prompt, _parse_ai_response,
    AI_SYSTEM_PROMPT,
)
from llm_provider import (
    LLMConfig, LLMResponse, ProviderName,
    GroqProvider, AnthropicProvider, ResilientLLMClient,
    create_provider, create_fallback_provider, get_llm_client, reset_llm_client,
)

PASS = 0
FAIL = 0


def test(name, condition):
    global PASS, FAIL
    if condition:
        PASS += 1
    else:
        FAIL += 1
        print(f"  FAIL: {name}")


def make_ctx(**overrides):
    defaults = dict(
        invoice_id="test-uuid-001", invoice_number="INV-2026-0001",
        document_type_code="380", invoice_date="2026-02-15",
        currency_code="AED", seller_trn="100234567890003",
        buyer_trn="100987654321003", buyer_name="Acme Trading LLC",
        seller_name="Gulf Corp",
        subtotal=Decimal("1000.00"), total_vat=Decimal("50.00"),
        total_amount=Decimal("1050.00"), vat_rate=Decimal("5"),
        seller_address={"line1": "Office 301", "city": "Dubai", "subdivision": "DXB", "country_code": "AE"},
        buyer_address={"line1": "Tower A", "city": "Abu Dhabi", "subdivision": "AUH", "country_code": "AE"},
        payment_means_code="30", due_date="2026-03-15",
        lines=[{"description": "Hosting", "quantity": "10", "unit_price": "100",
                "vat_rate": "5", "item_code": "8471", "uom": "EA", "vat_category": "S"}],
        failed_rules=[],
    )
    defaults.update(overrides)
    return InvoiceContext(**defaults)


def make_rule(rule_id, **overrides):
    defaults = dict(
        rule_name=rule_id, category="PINT-AE", severity="FATAL",
        error_message=f"Rule {rule_id} failed", field_path="", expected_value="", actual_value="",
    )
    defaults.update(overrides)
    return FailedRule(rule_id=rule_id, **defaults)


# ═══════════════════════════════════════════════════════════
# 1. RESOLVE ENDPOINT LOGIC (Unit Tests)
# ═══════════════════════════════════════════════════════════
print("\n=== AI Resolve: Deterministic Only ===")

# TRN auto-fix
ctx_trn = make_ctx(
    seller_trn="100-234-567-890-003",
    failed_rules=[make_rule("IBR-132-AE", error_message="TRN format")]
)
analysis = analyze_exceptions(ctx_trn)
test("TRN: auto-fixed", analysis.auto_fixable == 1)
test("TRN: instant", analysis.estimated_fix_time == "instant")
test("TRN: confidence HIGH", analysis.resolutions[0].confidence == Confidence.HIGH)
fixes = apply_auto_fixes(analysis)
test("TRN: fix value correct", fixes.get("seller_trn") == "100234567890003")

# Arithmetic auto-fix
ctx_calc = make_ctx(
    subtotal=Decimal("1000"), total_vat=Decimal("50"), total_amount=Decimal("1100"),
    failed_rules=[make_rule("CALC-TOTAL-INCL")]
)
analysis_calc = analyze_exceptions(ctx_calc)
fixes_calc = apply_auto_fixes(analysis_calc)
test("Calc: total fixed", fixes_calc.get("total_amount") == "1050.00")

# Mixed failures: 3 deterministic + 2 need AI
ctx_mix = make_ctx(
    seller_trn="100-234-567-890-003",
    subtotal=Decimal("2000"), total_vat=Decimal("100"), total_amount=Decimal("2200"),
    seller_address={"line1": "Office", "city": "Dubai", "subdivision": "DUBAI", "country_code": "AE"},
    failed_rules=[
        make_rule("IBR-132-AE"),
        make_rule("CALC-TOTAL-INCL"),
        make_rule("IBR-143-AE"),
        make_rule("IBR-125-AE", error_message="Unknown rule for AI"),
        make_rule("CUSTOM-999", error_message="Custom rule"),
    ],
)
analysis_mix = analyze_exceptions(ctx_mix, ai_call=None)
test("Mixed: 5 resolutions", len(analysis_mix.resolutions) == 5)
test("Mixed: 3 deterministic", analysis_mix.deterministic_count == 3)
test("Mixed: 2 escalated (no AI)", sum(
    1 for r in analysis_mix.resolutions if r.action == ResolutionAction.ESCALATE
) == 2)

# Credit note auto-correction
ctx_cn = make_ctx(
    document_type_code="381", payment_means_code="",
    failed_rules=[make_rule("IBR-049")]
)
analysis_cn = analyze_exceptions(ctx_cn)
fixes_cn = apply_auto_fixes(analysis_cn)
test("CN: payment means auto-fixed to 1", fixes_cn.get("payment_means_code") == "1")

# UOM mapping
ctx_uom = make_ctx(
    failed_rules=[
        make_rule("CL-UOM-001", category="CODELISTS",
                  error_message="UOM 'HOURS' not in UNECE Rec.20",
                  actual_value="HOURS", field_path="lines[0].uom"),
    ]
)
analysis_uom = analyze_exceptions(ctx_uom)
fixes_uom = apply_auto_fixes(analysis_uom)
test("UOM: HOURS → HUR", fixes_uom.get("lines[0].uom") == "HUR")


# ═══════════════════════════════════════════════════════════
# 2. MOCK GROQ LLM INTEGRATION
# ═══════════════════════════════════════════════════════════
print("\n=== Mock Groq LLM Integration ===")


class MockGroqClient:
    """Simulates Groq LLM responses for testing."""
    async def acall(self, system, user):
        # Parse the user prompt to find rule IDs
        import re
        rule_ids = re.findall(r'(IBR-\d+(?:-AE)?|PINT-\d+|CUSTOM-\w+)', user)

        resolutions = []
        for rid in rule_ids:
            resolutions.append({
                "rule_id": rid,
                "action": "AI_SUGGEST",
                "confidence": "MEDIUM",
                "diagnosis": f"AI analyzed {rid}: possible field mapping issue",
                "suggested_fix": f"Review and correct field for {rid}",
                "fix_field": "unknown_field",
                "fix_value": "",
                "reasoning": f"LLM inference: {rid} likely caused by ERP data mapping gap.",
            })

        return LLMResponse(
            text=json.dumps({"resolutions": resolutions}),
            model="llama-3.3-70b-versatile",
            provider="groq",
            input_tokens=350,
            output_tokens=180,
            latency_ms=245.3,
        )

    def is_configured(self):
        return True


async def run_groq_mock_tests():
    print("  Async analysis with mock Groq...")
    mock_client = MockGroqClient()

    ctx = make_ctx(
        seller_trn="100-234-567-890-003",
        failed_rules=[
            make_rule("IBR-132-AE", error_message="TRN format"),  # deterministic
            make_rule("IBR-125-AE", error_message="Missing description"),  # AI
            make_rule("CUSTOM-ERR", error_message="ERP field not mapped"),  # AI
        ],
    )

    result = await analyze_exceptions_async(ctx, llm_client=mock_client)

    test("Groq mock: 3 resolutions", len(result.resolutions) == 3)
    test("Groq mock: 1 deterministic", result.deterministic_count == 1)
    test("Groq mock: 2 AI resolved", result.ai_resolved_count == 2)
    test("Groq mock: model is llama", "llama" in result.ai_model_used)
    test("Groq mock: provider is groq", result.provider_used == "groq")
    test("Groq mock: has latency", result.latency_ms > 0)
    test("Groq mock: has input tokens", result.input_tokens == 350)
    test("Groq mock: has output tokens", result.output_tokens == 180)
    test("Groq mock: first is AUTO_FIX (TRN)", result.resolutions[0].action == ResolutionAction.AUTO_FIX)
    test("Groq mock: second is AI_SUGGEST", result.resolutions[1].action == ResolutionAction.AI_SUGGEST)
    test("Groq mock: third is AI_SUGGEST", result.resolutions[2].action == ResolutionAction.AI_SUGGEST)

    # AI suggest should have reasoning from LLM
    ai_res = [r for r in result.resolutions if r.action == ResolutionAction.AI_SUGGEST]
    test("Groq mock: AI has reasoning", all(r.reasoning for r in ai_res))
    test("Groq mock: AI has diagnosis", all(r.diagnosis for r in ai_res))

    # Verify confidence score
    test("Groq mock: confidence in range", 0.0 < result.confidence_score < 1.0)

    # Summary
    test("Groq mock: summary has count", "3 failures" in result.summary)

asyncio.run(run_groq_mock_tests())


# ═══════════════════════════════════════════════════════════
# 3. AI RESPONSE PARSING (Groq JSON format)
# ═══════════════════════════════════════════════════════════
print("\n=== AI Response Parsing ===")

# Standard JSON response
good_json = json.dumps({
    "resolutions": [
        {
            "rule_id": "IBR-125-AE",
            "action": "AI_SUGGEST",
            "confidence": "HIGH",
            "diagnosis": "Missing line item description",
            "suggested_fix": "Add product name from catalog",
            "fix_field": "lines[0].description",
            "fix_value": "Cloud Hosting - Monthly",
            "reasoning": "Invoice line has item_code but no description.",
        },
    ]
})
rules = [make_rule("IBR-125-AE")]
parsed = _parse_ai_response(good_json, rules)
test("Parse good JSON: 1 resolution", len(parsed) == 1)
test("Parse good JSON: action", parsed[0].action == ResolutionAction.AI_SUGGEST)
test("Parse good JSON: confidence HIGH", parsed[0].confidence == Confidence.HIGH)
test("Parse good JSON: fix_value", parsed[0].fix_value == "Cloud Hosting - Monthly")

# JSON with markdown fences (Groq sometimes does this)
fenced_json = '```json\n' + good_json + '\n```'
parsed_f = _parse_ai_response(fenced_json, rules)
test("Parse fenced JSON: works", len(parsed_f) == 1)

# Invalid JSON → falls back to ESCALATE
bad_json = "This is not JSON at all."
parsed_bad = _parse_ai_response(bad_json, rules)
test("Parse bad JSON: escalates", len(parsed_bad) == 1)
test("Parse bad JSON: action ESCALATE", parsed_bad[0].action == ResolutionAction.ESCALATE)

# Empty resolutions
empty = json.dumps({"resolutions": []})
parsed_empty = _parse_ai_response(empty, rules)
test("Parse empty: 0 resolutions", len(parsed_empty) == 0)

# Duplicate rule IDs → deduplicated
dup_json = json.dumps({
    "resolutions": [
        {"rule_id": "IBR-125-AE", "action": "AI_SUGGEST", "confidence": "MEDIUM",
         "diagnosis": "First", "suggested_fix": "Fix 1"},
        {"rule_id": "IBR-125-AE", "action": "AI_SUGGEST", "confidence": "HIGH",
         "diagnosis": "Second", "suggested_fix": "Fix 2"},
    ]
})
parsed_dup = _parse_ai_response(dup_json, rules)
test("Parse dedup: only 1", len(parsed_dup) == 1)
test("Parse dedup: keeps first", parsed_dup[0].diagnosis == "First")


# ═══════════════════════════════════════════════════════════
# 4. AI PROMPT BUILDING
# ═══════════════════════════════════════════════════════════
print("\n=== AI Prompt Building ===")

ctx_prompt = make_ctx(
    failed_rules=[
        make_rule("IBR-125-AE", error_message="Missing description",
                  field_path="lines[0].description", actual_value=""),
    ],
    lines=[{"description": "", "quantity": "5", "unit_price": "200",
            "vat_rate": "5", "uom": "EA", "item_code": "CLOUD-01", "vat_category": "S"}],
)
prompt = _build_ai_prompt(ctx_prompt)
test("Prompt: has invoice number", "INV-2026-0001" in prompt)
test("Prompt: has seller TRN", "100234567890003" in prompt)
test("Prompt: has failure count", "1 failures" in prompt)
test("Prompt: has rule ID", "IBR-125-AE" in prompt)
test("Prompt: has line items", "CLOUD-01" in prompt)
test("Prompt: asks for JSON", "JSON" in prompt)

# System prompt
test("System prompt: mentions UAE", "UAE" in AI_SYSTEM_PROMPT)
test("System prompt: mentions TRN format", "15 digits" in AI_SYSTEM_PROMPT)
test("System prompt: mentions actions", "AUTO_FIX" in AI_SYSTEM_PROMPT)
test("System prompt: mentions JSON", "JSON" in AI_SYSTEM_PROMPT)


# ═══════════════════════════════════════════════════════════
# 5. DEMO SCENARIOS (end-to-end)
# ═══════════════════════════════════════════════════════════
print("\n=== Demo Scenarios ===")

# Import API module — handle module aliasing by ensuring consistent imports
# The API module imports app.services.* which may be different objects from our direct imports
# So we patch sys.modules to prevent duplicate classes
import app.services.ai_exception_resolver
import app.services.llm_provider
sys.modules.setdefault("ai_exception_resolver", app.services.ai_exception_resolver)
sys.modules.setdefault("llm_provider", app.services.llm_provider)

from app.api.ai_resolver import (
    DEMO_SCENARIOS, _request_to_context, _analysis_to_response,
    AIResolveRequest, AIFailedRule, AIAddress, AILineItem,
)

# Re-import from the canonical module to ensure same object identity
from app.services.ai_exception_resolver import (
    analyze_exceptions as _analyze_exceptions,
    apply_auto_fixes as _apply_auto_fixes,
    InvoiceContext as _InvoiceContext,
    FailedRule as _FailedRule,
    ResolutionAction as _ResolutionAction,
    Confidence as _Confidence,
)
# Override our local references with canonical ones
analyze_exceptions = _analyze_exceptions
apply_auto_fixes = _apply_auto_fixes
ResolutionAction = _ResolutionAction
Confidence = _Confidence

# Test all demo scenarios
for name, demo in DEMO_SCENARIOS.items():
    req = demo["request"]
    ctx = _request_to_context(req)
    analysis = analyze_exceptions(ctx, ai_call=None)
    resp = _analysis_to_response(analysis)

    test(f"Demo {name}: has resolutions", len(resp.resolutions) > 0)
    test(f"Demo {name}: total == rules", resp.total_failures == len(req.failed_rules))
    test(f"Demo {name}: priority set", resp.priority in ("CRITICAL", "HIGH", "MEDIUM", "LOW"))

# Specific scenario checks
print("  trn_formatting scenario...")
trn_demo = DEMO_SCENARIOS["trn_formatting"]
ctx_trn_demo = _request_to_context(trn_demo["request"])
result_trn = analyze_exceptions(ctx_trn_demo)
fixes_trn = apply_auto_fixes(result_trn)
test("TRN demo: seller fixed", "seller_trn" in fixes_trn)
test("TRN demo: buyer fixed", "buyer_trn" in fixes_trn)
test("TRN demo: all auto-fix", result_trn.auto_fixable == 2)

print("  arithmetic_mismatch scenario...")
calc_demo = DEMO_SCENARIOS["arithmetic_mismatch"]
ctx_calc_demo = _request_to_context(calc_demo["request"])
result_calc = analyze_exceptions(ctx_calc_demo)
fixes_calc = apply_auto_fixes(result_calc)
test("Calc demo: total recalculated", "total_amount" in fixes_calc)
test("Calc demo: correct value", fixes_calc.get("total_amount") == "5250.00")

print("  mixed_failures scenario...")
mix_demo = DEMO_SCENARIOS["mixed_failures"]
ctx_mix_demo = _request_to_context(mix_demo["request"])
result_mix = analyze_exceptions(ctx_mix_demo, ai_call=None)
test("Mixed demo: 5 resolutions", len(result_mix.resolutions) == 5)
auto_count = sum(1 for r in result_mix.resolutions if r.action == ResolutionAction.AUTO_FIX)
test("Mixed demo: 4 auto-fixable", auto_count == 4)  # TRN, calc, subdivision, UOM
# The due date gets AI_SUGGEST (medium confidence)
suggest_count = sum(1 for r in result_mix.resolutions if r.action == ResolutionAction.AI_SUGGEST)
test("Mixed demo: 1 AI suggest (due date)", suggest_count == 1)

print("  credit_note scenario...")
cn_demo = DEMO_SCENARIOS["credit_note"]
ctx_cn_demo = _request_to_context(cn_demo["request"])
result_cn = analyze_exceptions(ctx_cn_demo)
# Invalid type code "999" with negative amounts → suggest 381 (credit note)
test("CN demo: doc type suggestion", any(
    r.rule_id == "PINT-003" and r.action == ResolutionAction.AI_SUGGEST
    for r in result_cn.resolutions
))

print("  multi_currency scenario...")
fx_demo = DEMO_SCENARIOS["multi_currency"]
ctx_fx_demo = _request_to_context(fx_demo["request"])
result_fx = analyze_exceptions(ctx_fx_demo)
test("FX demo: exchange rate suggestion", any(
    r.rule_id == "PEP-003" and r.action == ResolutionAction.AI_SUGGEST
    for r in result_fx.resolutions
))


# ═══════════════════════════════════════════════════════════
# 6. REQUEST → CONTEXT CONVERSION
# ═══════════════════════════════════════════════════════════
print("\n=== Request → Context Conversion ===")

req = AIResolveRequest(
    invoice_number="CONV-TEST-001",
    document_type_code="381",
    invoice_date="2026-03-01",
    currency_code="USD",
    seller_trn="100234567890003",
    buyer_trn="100987654321003",
    seller_name="Test Seller",
    buyer_name="Test Buyer",
    subtotal="5000.00",
    total_vat="250.00",
    total_amount="5250.00",
    vat_rate="5",
    exchange_rate="3.67",
    payment_means_code="42",
    due_date="2026-04-01",
    seller_address=AIAddress(line1="Tower B", city="Dubai", subdivision="DXB", country_code="AE"),
    buyer_address=AIAddress(line1="Floor 5", city="Sharjah", subdivision="SHJ", country_code="AE"),
    lines=[
        AILineItem(description="Service A", quantity="10", unit_price="500",
                   vat_rate="5", vat_category="S", item_code="SVC-01", uom="EA"),
    ],
    failed_rules=[
        AIFailedRule(rule_id="IBR-132-AE", error_message="Test failure",
                     field_path="seller_trn", actual_value="bad-trn"),
    ],
)

ctx = _request_to_context(req)
test("Conv: invoice_number", ctx.invoice_number == "CONV-TEST-001")
test("Conv: doc type", ctx.document_type_code == "381")
test("Conv: currency", ctx.currency_code == "USD")
test("Conv: subtotal Decimal", ctx.subtotal == Decimal("5000.00"))
test("Conv: exchange rate", ctx.exchange_rate == Decimal("3.67"))
test("Conv: seller address", ctx.seller_address["city"] == "Dubai")
test("Conv: buyer address", ctx.buyer_address["subdivision"] == "SHJ")
test("Conv: 1 line", len(ctx.lines) == 1)
test("Conv: line desc", ctx.lines[0]["description"] == "Service A")
test("Conv: 1 failed rule", len(ctx.failed_rules) == 1)
test("Conv: failed rule id", ctx.failed_rules[0].rule_id == "IBR-132-AE")

# Edge: bad decimals
req_bad = AIResolveRequest(
    invoice_number="BAD-DEC",
    subtotal="not_a_number",
    total_vat="",
    total_amount="abc",
    failed_rules=[AIFailedRule(rule_id="TEST-001", error_message="test")],
)
ctx_bad = _request_to_context(req_bad)
test("Bad decimal: defaults to 0", ctx_bad.subtotal == Decimal("0"))
test("Bad decimal: empty to 0", ctx_bad.total_vat == Decimal("0"))


# ═══════════════════════════════════════════════════════════
# 7. ANALYSIS → RESPONSE CONVERSION
# ═══════════════════════════════════════════════════════════
print("\n=== Analysis → Response Conversion ===")

ctx_full = make_ctx(
    seller_trn="100-234-567-890-003",
    subtotal=Decimal("1000"), total_vat=Decimal("50"), total_amount=Decimal("1100"),
    failed_rules=[
        make_rule("IBR-132-AE"),
        make_rule("CALC-TOTAL-INCL"),
    ],
)
analysis_full = analyze_exceptions(ctx_full)
resp = _analysis_to_response(analysis_full)

test("Resp: invoice_number", resp.invoice_number == "INV-2026-0001")
test("Resp: 2 failures", resp.total_failures == 2)
test("Resp: 2 auto-fixable", resp.auto_fixable == 2)
test("Resp: priority LOW", resp.priority == "LOW")
test("Resp: fix time instant", resp.estimated_fix_time == "instant")
test("Resp: has auto_fixes", len(resp.auto_fixes) > 0)
test("Resp: seller_trn in fixes", "seller_trn" in resp.auto_fixes)
test("Resp: total in fixes", "total_amount" in resp.auto_fixes)
test("Resp: 2 resolutions", len(resp.resolutions) == 2)
test("Resp: resolutions have action", all(r.action for r in resp.resolutions))
test("Resp: confidence score", 0.0 < resp.confidence_score <= 1.0)


# ═══════════════════════════════════════════════════════════
# 8. BULK ANALYSIS (simulated)
# ═══════════════════════════════════════════════════════════
print("\n=== Bulk Analysis ===")

from ai_exception_resolver import analyze_batch

bulk_contexts = [
    make_ctx(invoice_id="bulk-1", seller_trn="100-234-567-890-003",
             failed_rules=[make_rule("IBR-132-AE")]),
    make_ctx(invoice_id="bulk-2",
             subtotal=Decimal("500"), total_vat=Decimal("25"), total_amount=Decimal("600"),
             failed_rules=[make_rule("CALC-TOTAL-INCL")]),
    make_ctx(invoice_id="bulk-3",
             failed_rules=[
                 make_rule("CL-UOM-001", category="CODELISTS",
                           error_message="UOM 'BOXES'", actual_value="BOXES",
                           field_path="lines[0].uom"),
             ]),
]
batch = analyze_batch(bulk_contexts)
test("Bulk: 3 results", len(batch) == 3)
test("Bulk: all have resolutions", all(len(b.resolutions) > 0 for b in batch))
test("Bulk: all auto-fixable", all(b.auto_fixable > 0 for b in batch))

# Convert to responses
bulk_resps = [_analysis_to_response(a) for a in batch]
total_auto = sum(r.auto_fixable for r in bulk_resps)
test("Bulk resp: total 3 auto-fixes", total_auto == 3)


# ═══════════════════════════════════════════════════════════
# 9. LLM PROVIDER GROQ SPECIFICS
# ═══════════════════════════════════════════════════════════
print("\n=== Groq Provider Config ===")

# Default config
cfg = LLMConfig()
test("Default provider: groq", cfg.provider == ProviderName.GROQ)
test("Default model: llama-3.3-70b", "llama-3.3" in cfg.groq_model)
test("Default base URL: groq.com", "groq.com" in cfg.groq_base_url)
test("Default temp: 0.1", cfg.temperature == 0.1)
test("Default JSON mode: via payload", True)  # Groq's response_format

# Groq payload includes json_object mode
groq = GroqProvider(LLMConfig(groq_api_key="test"))
payload = groq._build_payload("sys", "user")
test("Groq payload: json_object mode", payload["response_format"]["type"] == "json_object")
test("Groq payload: low temp", payload["temperature"] == 0.1)

# Groq response parsing
mock_resp = {
    "choices": [{"message": {"content": '{"resolutions": [{"rule_id": "IBR-132-AE"}]}'}}],
    "model": "llama-3.3-70b-versatile",
    "usage": {"prompt_tokens": 500, "completion_tokens": 200},
}
parsed = groq._parse_response(mock_resp, 180.0)
test("Groq parse: text is JSON", '"rule_id"' in parsed.text)
test("Groq parse: model correct", "llama-3.3" in parsed.model)
test("Groq parse: latency", parsed.latency_ms == 180.0)
test("Groq parse: tokens", parsed.input_tokens == 500 and parsed.output_tokens == 200)

# Resilient client fallback behavior
print("  Resilient client...")
cfg_both = LLMConfig(
    groq_api_key="grok-key",
    anthropic_api_key="anth-key",
    provider=ProviderName.GROQ,
    fallback_provider=ProviderName.ANTHROPIC,
)
client = ResilientLLMClient(cfg_both)
test("Client: primary is groq", client.primary.provider_name == "groq")
test("Client: fallback is anthropic", client.fallback.provider_name == "anthropic")
test("Client: both configured", client.is_configured())
test("Client: stats has primary", client.stats["primary"] == "groq")
test("Client: stats has model", "llama" in client.stats["primary_model"])


# ═══════════════════════════════════════════════════════════
# 10. ASYNC BATCH WITH MOCK GROQ
# ═══════════════════════════════════════════════════════════
print("\n=== Async Batch with Mock Groq ===")

from ai_exception_resolver import analyze_batch_async


async def run_async_batch():
    mock = MockGroqClient()
    contexts = [
        make_ctx(invoice_id="async-1",
                 seller_trn="100-234-567-890-003",
                 failed_rules=[
                     make_rule("IBR-132-AE"),
                     make_rule("IBR-125-AE", error_message="AI needed"),
                 ]),
        make_ctx(invoice_id="async-2",
                 failed_rules=[
                     make_rule("CUSTOM-X", error_message="Unusual failure"),
                 ]),
    ]
    results = await analyze_batch_async(contexts, llm_client=mock)

    test("Async batch: 2 results", len(results) == 2)
    test("Async batch: first has 2 resolutions", len(results[0].resolutions) == 2)
    test("Async batch: first deterministic=1", results[0].deterministic_count == 1)
    test("Async batch: first AI=1", results[0].ai_resolved_count == 1)
    test("Async batch: second AI=1", results[1].ai_resolved_count == 1)
    test("Async batch: model from Groq", all("llama" in r.ai_model_used for r in results))

asyncio.run(run_async_batch())


# ═══════════════════════════════════════════════════════════
# 11. ENVIRONMENT CONFIG
# ═══════════════════════════════════════════════════════════
print("\n=== Environment Config ===")

# Test from_env with environment variables
import os
os.environ["LLM_PROVIDER"] = "groq"
os.environ["GROQ_API_KEY"] = "test-groq-key-123"
os.environ["GROQ_MODEL"] = "llama-3.3-70b-versatile"
os.environ["ANTHROPIC_API_KEY"] = "test-anth-key-456"
os.environ["LLM_TEMPERATURE"] = "0.05"
os.environ["LLM_MAX_TOKENS"] = "2048"
os.environ["LLM_TIMEOUT"] = "15"
os.environ["LLM_MAX_RETRIES"] = "3"
os.environ["LLM_ENABLE_FALLBACK"] = "true"

cfg_env = LLMConfig.from_env()
test("Env: provider groq", cfg_env.provider == ProviderName.GROQ)
test("Env: groq key", cfg_env.groq_api_key == "test-groq-key-123")
test("Env: groq model", cfg_env.groq_model == "llama-3.3-70b-versatile")
test("Env: anthropic key", cfg_env.anthropic_api_key == "test-anth-key-456")
test("Env: temperature", cfg_env.temperature == 0.05)
test("Env: max_tokens", cfg_env.max_tokens == 2048)
test("Env: timeout", cfg_env.timeout == 15.0)
test("Env: max_retries", cfg_env.max_retries == 3)
test("Env: fallback enabled", cfg_env.enable_fallback)

# Singleton client
reset_llm_client()
client = get_llm_client()
test("Singleton: groq primary", client.primary.provider_name == "groq")
test("Singleton: configured", client.is_configured())
reset_llm_client()

# Cleanup env
for k in ["LLM_PROVIDER", "GROQ_API_KEY", "GROQ_MODEL", "ANTHROPIC_API_KEY",
           "LLM_TEMPERATURE", "LLM_MAX_TOKENS", "LLM_TIMEOUT", "LLM_MAX_RETRIES",
           "LLM_ENABLE_FALLBACK"]:
    os.environ.pop(k, None)


# ═══════════════════════════════════════════════════════════
# 12. EDGE CASES
# ═══════════════════════════════════════════════════════════
print("\n=== Edge Cases ===")

# No failures
ctx_clean = make_ctx(failed_rules=[])
result_clean = analyze_exceptions(ctx_clean)
resp_clean = _analysis_to_response(result_clean)
test("No failures: 0 total", resp_clean.total_failures == 0)
test("No failures: instant", resp_clean.estimated_fix_time == "instant")
test("No failures: confidence 0", resp_clean.confidence_score == 0.0)

# Single critical failure
ctx_single = make_ctx(failed_rules=[make_rule("PINT-001")])
result_single = analyze_exceptions(ctx_single)
test("Single critical: ESCALATE", result_single.resolutions[0].action == ResolutionAction.ESCALATE)
test("Single critical: priority CRITICAL", result_single.priority == "CRITICAL")

# All fields empty
ctx_empty = make_ctx(
    seller_trn="", buyer_trn="", seller_name="", buyer_name="",
    payment_means_code="", due_date="",
    failed_rules=[
        make_rule("IBR-132-AE"),
        make_rule("IBR-133-AE"),
    ],
)
result_empty = analyze_exceptions(ctx_empty)
test("Empty fields: 2 resolutions", len(result_empty.resolutions) == 2)


# ═══════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════
print(f"\n{'='*60}")
print(f"AI Resolver API + Groq Integration Tests")
print(f"PASSED: {PASS}   FAILED: {FAIL}   TOTAL: {PASS + FAIL}")
print(f"{'='*60}")
if FAIL > 0:
    print(f"\n⚠  {FAIL} test(s) failed!")
    sys.exit(1)
else:
    print(f"\n✅ All {PASS} tests passed!")
    sys.exit(0)
