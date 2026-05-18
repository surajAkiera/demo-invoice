"""
Tests — AI Exception Resolution Engine v2 + LLM Provider
Session 11 · Aarama E-Invoicing Platform

Covers:
  - LLM provider abstraction (Groq, Anthropic, Resilient client)
  - Deterministic resolvers (all PINT-AE v2 rules)
  - AI prompt building and response parsing
  - Async analyzer
  - Batch analysis
  - Auto-fix application
  - ORM bridge
"""
import sys
import os
import json
import asyncio
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app", "services"))

# Import directly from modules to avoid SQLAlchemy dependency chain
from ai_exception_resolver import (
    analyze_exceptions, analyze_exceptions_async,
    apply_auto_fixes, build_exception_update,
    InvoiceContext, FailedRule, Resolution, ExceptionAnalysis,
    ResolutionAction, Confidence,
    _check_trn_format, _fix_trn, _check_arithmetic, _fix_arithmetic,
    _check_vat_calculation, _resolve_deterministic,
    _build_ai_prompt, _parse_ai_response,
    AI_SYSTEM_PROMPT, build_context_from_orm,
    analyze_batch,
    VALID_SUBDIVISIONS, VALID_PAYMENT_MEANS, EMIRATE_MAP, UOM_MAP,
)
from llm_provider import (
    LLMConfig, LLMResponse, ProviderName,
    GroqProvider, AnthropicProvider, ResilientLLMClient,
    create_provider, create_fallback_provider,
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
        seller_name="Aarama Ventures LLP",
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
# 1. LLM PROVIDER TESTS
# ═══════════════════════════════════════════════════════════
print("\n=== LLM Provider Tests ===")

# Config
print("  Config...")
cfg = LLMConfig()
test("default provider is groq", cfg.provider == ProviderName.GROQ)
test("default model is llama-3.3-70b", "llama-3.3" in cfg.groq_model)
test("default fallback is anthropic", cfg.fallback_provider == ProviderName.ANTHROPIC)
test("default temperature is 0.1", cfg.temperature == 0.1)

cfg_env = LLMConfig.from_env()
test("from_env returns LLMConfig", isinstance(cfg_env, LLMConfig))

# Provider creation
print("  Provider creation...")
groq = GroqProvider(cfg)
test("groq provider name", groq.provider_name == "groq")
test("groq model name", "llama" in groq.model_name)
test("groq not configured without key", not groq.is_configured())

cfg_with_key = LLMConfig(groq_api_key="test-key-123")
groq_keyed = GroqProvider(cfg_with_key)
test("groq configured with key", groq_keyed.is_configured())

anthropic = AnthropicProvider(cfg)
test("anthropic provider name", anthropic.provider_name == "anthropic")
test("anthropic not configured without key", not anthropic.is_configured())

# Factory
print("  Factory...")
provider = create_provider(cfg)
test("create_provider returns GroqProvider", isinstance(provider, GroqProvider))

cfg_anth = LLMConfig(provider=ProviderName.ANTHROPIC)
provider_a = create_provider(cfg_anth)
test("create_provider anthropic", isinstance(provider_a, AnthropicProvider))

# Fallback
cfg_fb = LLMConfig(groq_api_key="grok-key", anthropic_api_key="anth-key")
fb = create_fallback_provider(cfg_fb)
test("fallback provider is anthropic", isinstance(fb, AnthropicProvider))

cfg_no_fb = LLMConfig(enable_fallback=False)
test("no fallback when disabled", create_fallback_provider(cfg_no_fb) is None)

cfg_same = LLMConfig(provider=ProviderName.GROQ, fallback_provider=ProviderName.GROQ)
test("no fallback when same as primary", create_fallback_provider(cfg_same) is None)

# Resilient client
print("  Resilient client...")
client = ResilientLLMClient(cfg_fb)
test("client primary is groq", client.primary.provider_name == "groq")
test("client has fallback", client.fallback is not None)
test("client stats keys", "calls" in client.stats and "primary" in client.stats)

# Client without any configured providers returns error
resp = client.call("system", "user")
test("unconfigured client returns error", resp.error is not None)
test("error mentions API keys", "failed" in resp.error.lower() or "key" in resp.error.lower())

# LLMResponse
print("  LLMResponse...")
lr = LLMResponse(text="hello", model="test-model", provider="test")
test("response text", lr.text == "hello")
test("response model", lr.model == "test-model")
test("response no error", lr.error is None)

lr_err = LLMResponse(text="", model="test", provider="test", error="timeout")
test("error response", lr_err.error == "timeout")

# Groq payload building
print("  Groq payload...")
groq_p = GroqProvider(LLMConfig(groq_api_key="key"))
payload = groq_p._build_payload("system", "user")
test("payload has model", payload["model"] == "llama-3.3-70b-versatile")
test("payload has messages", len(payload["messages"]) == 2)
test("payload has json format", payload["response_format"]["type"] == "json_object")
test("payload system message", payload["messages"][0]["role"] == "system")
test("payload user message", payload["messages"][1]["content"] == "user")

# Anthropic payload building
print("  Anthropic payload...")
anth_p = AnthropicProvider(LLMConfig(anthropic_api_key="key"))
payload_a = anth_p._build_payload("system", "user")
test("anthropic has system field", payload_a["system"] == "system")
test("anthropic has messages", len(payload_a["messages"]) == 1)
test("anthropic model", "claude" in payload_a["model"])

# Groq response parsing
print("  Response parsing...")
mock_groq_resp = {
    "choices": [{"message": {"content": '{"resolutions": []}'}}],
    "model": "llama-3.3-70b-versatile",
    "usage": {"prompt_tokens": 100, "completion_tokens": 50},
}
parsed = groq_p._parse_response(mock_groq_resp, 150.0)
test("parsed groq text", parsed.text == '{"resolutions": []}')
test("parsed groq model", "llama" in parsed.model)
test("parsed groq latency", parsed.latency_ms == 150.0)
test("parsed groq input tokens", parsed.input_tokens == 100)
test("parsed groq output tokens", parsed.output_tokens == 50)

mock_anth_resp = {
    "content": [{"type": "text", "text": '{"resolutions": []}'}],
    "model": "claude-sonnet-4-20250514",
    "usage": {"input_tokens": 200, "output_tokens": 80},
}
parsed_a = anth_p._parse_response(mock_anth_resp, 300.0)
test("parsed anthropic text", parsed_a.text == '{"resolutions": []}')
test("parsed anthropic provider", parsed_a.provider == "anthropic")


# ═══════════════════════════════════════════════════════════
# 2. TRN FORMAT TESTS
# ═══════════════════════════════════════════════════════════
print("\n=== TRN Format Tests ===")

ok, msg = _check_trn_format("100234567890003")
test("valid TRN passes", ok)
ok, msg = _check_trn_format("")
test("empty TRN fails", not ok)
ok, msg = _check_trn_format("12345")
test("short TRN fails", not ok and "5 digits" in msg)
ok, msg = _check_trn_format("100-234-567-890-003")
test("TRN with dashes fails format check", not ok)
ok, msg = _check_trn_format("200234567890003")
test("TRN not starting with 1 fails", not ok and "start" in msg.lower())
ok, msg = _check_trn_format("100234567890001")
test("TRN not ending with 03 fails", not ok and "end" in msg.lower())
ok, msg = _check_trn_format("10023456789ABCD")
test("TRN with letters fails", not ok)

# TRN fixing
test("fix dashed TRN", _fix_trn("100-234-567-890-003") == "100234567890003")
test("fix TRN with spaces", _fix_trn("100 234 567 890 003") == "100234567890003")
test("fix TRN with prefix", _fix_trn("TRN:100234567890003") == "100234567890003")
test("fix TRN with AE prefix", _fix_trn("AE100234567890003") == "100234567890003")
test("fix empty TRN returns None", _fix_trn("") is None)
test("fix unfixable TRN returns None", _fix_trn("123") is None)
test("fix dotted TRN", _fix_trn("100.234.567.890.003") == "100234567890003")


# ═══════════════════════════════════════════════════════════
# 3. ARITHMETIC TESTS
# ═══════════════════════════════════════════════════════════
print("\n=== Arithmetic Tests ===")

ok, msg = _check_arithmetic(Decimal("1000"), Decimal("50"), Decimal("1050"))
test("correct arithmetic passes", ok)
ok, msg = _check_arithmetic(Decimal("1000"), Decimal("50"), Decimal("1051"))
test("wrong arithmetic fails", not ok and "Expected total 1050.00" in msg)
ok, msg = _check_arithmetic(Decimal("100.33"), Decimal("5.02"), Decimal("105.35"))
test("rounding arithmetic passes", ok)

test("fix arithmetic", _fix_arithmetic(Decimal("1000"), Decimal("50")) == Decimal("1050.00"))

ok, msg = _check_vat_calculation(Decimal("1000"), Decimal("50"), Decimal("5"))
test("correct VAT passes", ok)
ok, msg = _check_vat_calculation(Decimal("1000"), Decimal("55"), Decimal("5"))
test("wrong VAT fails", not ok)


# ═══════════════════════════════════════════════════════════
# 4. DETERMINISTIC RESOLVER TESTS
# ═══════════════════════════════════════════════════════════
print("\n=== Deterministic Resolver Tests ===")

# Seller TRN (IBR-132-AE)
print("  TRN rules...")
ctx_bad_trn = make_ctx(seller_trn="100-345-678-900-003")
rule_trn = make_rule("IBR-132-AE", error_message="Seller TRN format invalid")
res = _resolve_deterministic(ctx_bad_trn, rule_trn)
test("IBR-132-AE: dashed TRN → AUTO_FIX", res and res.action == ResolutionAction.AUTO_FIX)
test("IBR-132-AE: fix value is clean", res and res.fix_value == "100345678900003")
test("IBR-132-AE: high confidence", res and res.confidence == Confidence.HIGH)

ctx_unfixable_trn = make_ctx(seller_trn="999")
res2 = _resolve_deterministic(ctx_unfixable_trn, rule_trn)
test("IBR-132-AE: unfixable → ESCALATE", res2 and res2.action == ResolutionAction.ESCALATE)

# Buyer TRN (IBR-133-AE)
ctx_bad_buyer = make_ctx(buyer_trn="100-987-654-321-003")
rule_buyer = make_rule("IBR-133-AE")
res3 = _resolve_deterministic(ctx_bad_buyer, rule_buyer)
test("IBR-133-AE: dashed buyer TRN → AUTO_FIX", res3 and res3.action == ResolutionAction.AUTO_FIX)

# FTA-001 (legacy alias)
res_fta1 = _resolve_deterministic(ctx_bad_trn, make_rule("FTA-001"))
test("FTA-001: legacy alias works", res_fta1 and res_fta1.action == ResolutionAction.AUTO_FIX)

# Arithmetic (CALC-TOTAL-INCL)
print("  Arithmetic rules...")
ctx_bad_math = make_ctx(subtotal=Decimal("1000"), total_vat=Decimal("50"), total_amount=Decimal("1100"))
rule_math = make_rule("CALC-TOTAL-INCL", error_message="Total mismatch")
res4 = _resolve_deterministic(ctx_bad_math, rule_math)
test("CALC-TOTAL-INCL: auto-fix total", res4 and res4.action == ResolutionAction.AUTO_FIX)
test("CALC-TOTAL-INCL: correct value", res4 and res4.fix_value == "1050.00")

# FTA-004 (legacy alias for arithmetic)
res_fta4 = _resolve_deterministic(ctx_bad_math, make_rule("FTA-004"))
test("FTA-004: legacy alias", res_fta4 and res_fta4.action == ResolutionAction.AUTO_FIX)

# VAT calculation (CALC-TAX-TOTAL)
print("  VAT rules...")
ctx_bad_vat = make_ctx(subtotal=Decimal("1000"), total_vat=Decimal("55"), vat_rate=Decimal("5"))
rule_vat = make_rule("CALC-TAX-TOTAL")
res5 = _resolve_deterministic(ctx_bad_vat, rule_vat)
test("CALC-TAX-TOTAL: auto-fix VAT", res5 and res5.action == ResolutionAction.AUTO_FIX)
test("CALC-TAX-TOTAL: correct VAT", res5 and res5.fix_value == "50.00")

# Payment Means (IBR-049)
print("  Payment means...")
ctx_no_pmc = make_ctx(payment_means_code="", document_type_code="380")
rule_pmc = make_rule("IBR-049")
res6 = _resolve_deterministic(ctx_no_pmc, rule_pmc)
test("IBR-049: missing PMC → AI_SUGGEST", res6 and res6.action == ResolutionAction.AI_SUGGEST)
test("IBR-049: suggests bank transfer", res6 and res6.fix_value == "30")

ctx_cn = make_ctx(payment_means_code="", document_type_code="381")
res7 = _resolve_deterministic(ctx_cn, rule_pmc)
test("IBR-049: credit note → AUTO_FIX '1'", res7 and res7.action == ResolutionAction.AUTO_FIX)
test("IBR-049: credit note value", res7 and res7.fix_value == "1")

# Due Date (IBR-127-AE)
print("  Due date...")
ctx_no_due = make_ctx(due_date="", invoice_date="2026-02-15")
rule_due = make_rule("IBR-127-AE")
res8 = _resolve_deterministic(ctx_no_due, rule_due)
test("IBR-127-AE: missing due → AI_SUGGEST", res8 and res8.action == ResolutionAction.AI_SUGGEST)
test("IBR-127-AE: suggests +30 days", res8 and "2026-03-17" in res8.fix_value)

# Document Type (PINT-003)
print("  Document type...")
ctx_bad_type = make_ctx(document_type_code="999", total_amount=Decimal("-500"))
rule_type = make_rule("PINT-003")
res9 = _resolve_deterministic(ctx_bad_type, rule_type)
test("PINT-003: negative total → suggest 381", res9 and res9.fix_value == "381")

ctx_bad_type2 = make_ctx(document_type_code="999", total_amount=Decimal("500"))
res10 = _resolve_deterministic(ctx_bad_type2, rule_type)
test("PINT-003: positive total → suggest 380", res10 and res10.fix_value == "380")

# Invoice Number (PINT-001)
print("  Invoice number...")
res11 = _resolve_deterministic(make_ctx(), make_rule("PINT-001"))
test("PINT-001: → ESCALATE", res11 and res11.action == ResolutionAction.ESCALATE)

# Seller Address (IBR-143-AE)
print("  Address rules...")
ctx_bad_addr = make_ctx(seller_address={"line1": "Office 1", "city": "Dubai", "subdivision": "Dubai", "country_code": "AE"})
rule_addr = make_rule("IBR-143-AE")
res12 = _resolve_deterministic(ctx_bad_addr, rule_addr)
test("IBR-143-AE: 'Dubai' → AUTO_FIX 'DXB'", res12 and res12.action == ResolutionAction.AUTO_FIX)
test("IBR-143-AE: fix value is DXB", res12 and res12.fix_value == "DXB")

ctx_incomplete = make_ctx(seller_address={"country_code": "AE"})
res13 = _resolve_deterministic(ctx_incomplete, rule_addr)
test("IBR-143-AE: missing fields → AI_SUGGEST", res13 and res13.action == ResolutionAction.AI_SUGGEST)

# Exchange Rate (PEP-003)
print("  Exchange rate...")
ctx_usd = make_ctx(currency_code="USD", exchange_rate=None)
rule_fx = make_rule("PEP-003")
res14 = _resolve_deterministic(ctx_usd, rule_fx)
test("PEP-003: USD no rate → AI_SUGGEST", res14 and res14.action == ResolutionAction.AI_SUGGEST)

# UOM Code List (CL-xxx)
print("  Code list UOM...")
rule_uom = make_rule("CL-001", error_message="'BOXES' not in UNECE Rec.20", actual_value="BOXES")
res15 = _resolve_deterministic(make_ctx(), rule_uom)
test("CL-001: BOXES → AUTO_FIX BX", res15 and res15.action == ResolutionAction.AUTO_FIX)
test("CL-001: fix value BX", res15 and res15.fix_value == "BX")

rule_uom2 = make_rule("CL-001", error_message="'HOURS' not in UNECE Rec.20", actual_value="HOURS")
res16 = _resolve_deterministic(make_ctx(), rule_uom2)
test("CL-001: HOURS → HUR", res16 and res16.fix_value == "HUR")

rule_uom3 = make_rule("CL-001", error_message="'KGS' not in UNECE Rec.20", actual_value="KGS")
res17 = _resolve_deterministic(make_ctx(), rule_uom3)
test("CL-001: KGS → KGM", res17 and res17.fix_value == "KGM")

# Unknown rule returns None → AI escalation
res_none = _resolve_deterministic(make_ctx(), make_rule("IBR-125-AE"))
test("IBR-125-AE: unknown → returns None for AI", res_none is None)


# ═══════════════════════════════════════════════════════════
# 5. AI PROMPT BUILDING
# ═══════════════════════════════════════════════════════════
print("\n=== AI Prompt Tests ===")

ctx_prompt = make_ctx(
    failed_rules=[make_rule("IBR-125-AE", error_message="Item description missing", field_path="lines[0].description")],
)
prompt = _build_ai_prompt(ctx_prompt)
test("prompt includes invoice number", "INV-2026-0001" in prompt)
test("prompt includes seller", "Aarama" in prompt)
test("prompt includes rule", "IBR-125-AE" in prompt)
test("prompt includes failure count", "1 failures" in prompt)
test("prompt includes field path", "lines[0].description" in prompt)
test("prompt includes line items", "Hosting" in prompt)
test("prompt includes address", "Dubai" in prompt)

# System prompt
test("system prompt has UAE context", "UAE" in AI_SYSTEM_PROMPT)
test("system prompt has JSON instruction", "JSON" in AI_SYSTEM_PROMPT)
test("system prompt has PINT-AE rules", "PINT-AE" in AI_SYSTEM_PROMPT)
test("system prompt has TRN format", "15 digits" in AI_SYSTEM_PROMPT)
test("system prompt has valid actions", "AUTO_FIX" in AI_SYSTEM_PROMPT)


# ═══════════════════════════════════════════════════════════
# 6. AI RESPONSE PARSING
# ═══════════════════════════════════════════════════════════
print("\n=== AI Response Parsing ===")

# Valid response
valid_resp = json.dumps({
    "resolutions": [
        {
            "rule_id": "IBR-125-AE",
            "diagnosis": "Item description is empty",
            "suggested_fix": "Add description from ERP catalog",
            "fix_field": "lines[0].description",
            "fix_value": "Cloud Hosting - Monthly",
            "confidence": "MEDIUM",
            "action": "AI_SUGGEST",
            "reasoning": "No description found. Suggesting from item context.",
        }
    ]
})
parsed = _parse_ai_response(valid_resp, [make_rule("IBR-125-AE")])
test("parse valid: 1 resolution", len(parsed) == 1)
test("parse valid: rule_id", parsed[0].rule_id == "IBR-125-AE")
test("parse valid: action", parsed[0].action == ResolutionAction.AI_SUGGEST)
test("parse valid: confidence", parsed[0].confidence == Confidence.MEDIUM)
test("parse valid: fix_field", parsed[0].fix_field == "lines[0].description")

# Response with markdown fences
fenced = "```json\n" + valid_resp + "\n```"
parsed2 = _parse_ai_response(fenced, [make_rule("IBR-125-AE")])
test("parse fenced: works", len(parsed2) == 1 and parsed2[0].rule_id == "IBR-125-AE")

# Invalid JSON → escalation fallbacks
parsed3 = _parse_ai_response("this is not json at all", [make_rule("R1"), make_rule("R2")])
test("parse invalid: fallback escalations", len(parsed3) == 2)
test("parse invalid: all ESCALATE", all(r.action == ResolutionAction.ESCALATE for r in parsed3))

# Duplicate rule IDs → deduplicated
dup_resp = json.dumps({
    "resolutions": [
        {"rule_id": "R1", "action": "AUTO_FIX", "confidence": "HIGH", "diagnosis": "fix1", "suggested_fix": "f1"},
        {"rule_id": "R1", "action": "AI_SUGGEST", "confidence": "LOW", "diagnosis": "fix2", "suggested_fix": "f2"},
    ]
})
parsed4 = _parse_ai_response(dup_resp, [make_rule("R1")])
test("parse dedup: only 1 resolution", len(parsed4) == 1)

# Unknown action/confidence → defaults
weird_resp = json.dumps({
    "resolutions": [
        {"rule_id": "R1", "action": "UNKNOWN_ACTION", "confidence": "SUPER_HIGH", "diagnosis": "d", "suggested_fix": "f"},
    ]
})
parsed5 = _parse_ai_response(weird_resp, [make_rule("R1")])
test("parse unknown: defaults to ESCALATE", parsed5[0].action == ResolutionAction.ESCALATE)
test("parse unknown: defaults to LOW", parsed5[0].confidence == Confidence.LOW)


# ═══════════════════════════════════════════════════════════
# 7. FULL ANALYSIS (deterministic only)
# ═══════════════════════════════════════════════════════════
print("\n=== Full Analysis Tests ===")

# All deterministic
ctx_all_det = make_ctx(
    seller_trn="100-234-567-890-003",
    subtotal=Decimal("1000"), total_vat=Decimal("50"), total_amount=Decimal("1100"),
    failed_rules=[
        make_rule("IBR-132-AE", error_message="TRN format"),
        make_rule("CALC-TOTAL-INCL", error_message="Total mismatch"),
    ],
)
analysis = analyze_exceptions(ctx_all_det)
test("analysis: 2 failures", analysis.total_failures == 2)
test("analysis: 2 auto-fixable", analysis.auto_fixable == 2)
test("analysis: 0 review", analysis.needs_review == 0)
test("analysis: priority LOW", analysis.priority == "LOW")
test("analysis: instant fix", analysis.estimated_fix_time == "instant")
test("analysis: high confidence", analysis.confidence_score >= 0.9)
test("analysis: deterministic count", analysis.deterministic_count == 2)
test("analysis: ai count 0", analysis.ai_resolved_count == 0)
test("analysis: no ai model", analysis.ai_model_used == "")

# Mixed deterministic + AI needed (no AI configured)
ctx_mixed = make_ctx(
    seller_trn="100-234-567-890-003",
    failed_rules=[
        make_rule("IBR-132-AE"),
        make_rule("IBR-125-AE"),  # No deterministic resolver
    ],
)
analysis2 = analyze_exceptions(ctx_mixed)
test("mixed: 2 failures", analysis2.total_failures == 2)
test("mixed: 1 auto-fixable", analysis2.auto_fixable == 1)
test("mixed: 1 needs review", analysis2.needs_review == 1)
test("mixed: deterministic 1", analysis2.deterministic_count == 1)

# With mock AI call
def mock_ai_call(system, user):
    return json.dumps({
        "resolutions": [{
            "rule_id": "IBR-125-AE",
            "action": "AI_SUGGEST",
            "confidence": "MEDIUM",
            "diagnosis": "Missing item description",
            "suggested_fix": "Add 'Cloud Hosting' from context",
            "fix_field": "lines[0].description",
            "fix_value": "Cloud Hosting",
            "reasoning": "Inferred from line item context",
        }]
    })

analysis3 = analyze_exceptions(ctx_mixed, ai_call=mock_ai_call)
test("with AI: 2 resolutions", len(analysis3.resolutions) == 2)
test("with AI: ai_resolved 1", analysis3.ai_resolved_count == 1)
test("with AI: model unknown (simple call)", analysis3.ai_model_used == "unknown")

# AI failure → escalation
def broken_ai(system, user):
    raise ConnectionError("Groq API down")

analysis4 = analyze_exceptions(ctx_mixed, ai_call=broken_ai)
test("broken AI: still 2 resolutions", len(analysis4.resolutions) == 2)
test("broken AI: IBR-125-AE escalated", any(
    r.rule_id == "IBR-125-AE" and r.action == ResolutionAction.ESCALATE
    for r in analysis4.resolutions
))

# No failures
ctx_clean = make_ctx(failed_rules=[])
analysis5 = analyze_exceptions(ctx_clean)
test("no failures: 0 total", analysis5.total_failures == 0)
test("no failures: 0 resolutions", len(analysis5.resolutions) == 0)


# ═══════════════════════════════════════════════════════════
# 8. ASYNC ANALYSIS
# ═══════════════════════════════════════════════════════════
print("\n=== Async Analysis Tests ===")


class MockLLMClient:
    """Mock LLM client for testing async path."""
    async def acall(self, system, user):
        return LLMResponse(
            text=json.dumps({
                "resolutions": [{
                    "rule_id": "IBR-125-AE",
                    "action": "AI_SUGGEST",
                    "confidence": "HIGH",
                    "diagnosis": "Test async diagnosis",
                    "suggested_fix": "Async fix",
                    "fix_field": "test_field",
                    "fix_value": "test_value",
                    "reasoning": "Async reasoning",
                }]
            }),
            model="llama-3.3-70b-versatile",
            provider="groq",
            input_tokens=150,
            output_tokens=80,
            latency_ms=200.0,
        )

    def is_configured(self):
        return True


async def run_async_tests():
    mock_client = MockLLMClient()
    ctx = make_ctx(failed_rules=[
        make_rule("IBR-132-AE", error_message="TRN format"),
        make_rule("IBR-125-AE", error_message="Missing description"),
    ], seller_trn="100-234-567-890-003")

    result = await analyze_exceptions_async(ctx, llm_client=mock_client)
    test("async: 2 resolutions", len(result.resolutions) == 2)
    test("async: deterministic 1", result.deterministic_count == 1)
    test("async: ai resolved 1", result.ai_resolved_count == 1)
    test("async: model from mock", "llama" in result.ai_model_used)
    test("async: provider groq", result.provider_used == "groq")
    test("async: has latency", result.latency_ms == 200.0)
    test("async: has tokens", result.input_tokens == 150)

    # Async with no client → escalation
    result2 = await analyze_exceptions_async(ctx, llm_client=None)
    test("async no client: escalates AI rules", any(
        r.rule_id == "IBR-125-AE" and r.action == ResolutionAction.ESCALATE
        for r in result2.resolutions
    ))

asyncio.run(run_async_tests())


# ═══════════════════════════════════════════════════════════
# 9. AUTO-FIX APPLICATION
# ═══════════════════════════════════════════════════════════
print("\n=== Auto-Fix Tests ===")

analysis_fix = analyze_exceptions(make_ctx(
    seller_trn="100-234-567-890-003",
    subtotal=Decimal("1000"), total_vat=Decimal("50"), total_amount=Decimal("1100"),
    payment_means_code="", document_type_code="381",
    failed_rules=[
        make_rule("IBR-132-AE"),
        make_rule("CALC-TOTAL-INCL"),
        make_rule("IBR-049"),
    ],
))
fixes = apply_auto_fixes(analysis_fix)
test("auto-fix: seller_trn fixed", "seller_trn" in fixes)
test("auto-fix: total_amount fixed", "total_amount" in fixes and fixes["total_amount"] == "1050.00")
test("auto-fix: payment_means for CN", "payment_means_code" in fixes and fixes["payment_means_code"] == "1")


# ═══════════════════════════════════════════════════════════
# 10. EXCEPTION UPDATE BUILDER
# ═══════════════════════════════════════════════════════════
print("\n=== Exception Update Builder ===")

update = build_exception_update(analysis_fix)
test("update: agent_action AUTO_RESOLVED", update["agent_action"] == "AUTO_RESOLVED")
test("update: status RESOLVED", update["status"] == "RESOLVED")
test("update: has resolution details", "resolutions" in update["resolution_details"])
test("update: has provider field", "provider" in update["resolution_details"])
test("update: has token tracking", "tokens" in update["resolution_details"])
test("update: has deterministic_count", update["resolution_details"]["deterministic_count"] >= 0)

# Analysis with only AI suggestions → IN_PROGRESS
ctx_suggest = make_ctx(
    currency_code="USD", exchange_rate=None,
    failed_rules=[make_rule("PEP-003")],
)
analysis_suggest = analyze_exceptions(ctx_suggest)
update_suggest = build_exception_update(analysis_suggest)
test("suggest update: AI_REVIEWED", update_suggest["agent_action"] == "AI_REVIEWED")
test("suggest update: IN_PROGRESS", update_suggest["status"] == "IN_PROGRESS")


# ═══════════════════════════════════════════════════════════
# 11. BATCH ANALYSIS
# ═══════════════════════════════════════════════════════════
print("\n=== Batch Analysis ===")

contexts = [
    make_ctx(invoice_id="inv-1", seller_trn="100-1-2-3", failed_rules=[make_rule("IBR-132-AE")]),
    make_ctx(invoice_id="inv-2", subtotal=Decimal("500"), total_vat=Decimal("25"), total_amount=Decimal("600"),
             failed_rules=[make_rule("CALC-TOTAL-INCL")]),
]
batch = analyze_batch(contexts)
test("batch: 2 results", len(batch) == 2)
test("batch: first is inv-1", batch[0].invoice_id == "inv-1")
test("batch: second is inv-2", batch[1].invoice_id == "inv-2")


# ═══════════════════════════════════════════════════════════
# 12. ORM BRIDGE
# ═══════════════════════════════════════════════════════════
print("\n=== ORM Bridge ===")


class FakeInvoice:
    id = "fake-uuid"
    invoice_number = "INV-FAKE-001"
    document_type_code = "380"
    invoice_date = "2026-01-01"
    currency_code = "AED"
    seller_trn = "100234567890003"
    seller_name = "Test Seller"
    buyer_trn = "100987654321003"
    buyer_name = "Test Buyer"
    subtotal = Decimal("500")
    total_vat = Decimal("25")
    total_amount = Decimal("525")
    seller_address = {"line1": "Street", "city": "Dubai", "subdivision": "DXB", "country_code": "AE"}
    buyer_address = {}
    payment_means_code = "30"
    due_date = "2026-02-01"
    lines = []


class FakeValidation:
    def __init__(self, rule_id, passed, **kwargs):
        self.rule_id = rule_id
        self.passed = passed
        self.rule_name = kwargs.get("rule_name", rule_id)
        self.rule_category = kwargs.get("rule_category", "PINT")
        self.severity = kwargs.get("severity", "FATAL")
        self.error_message = kwargs.get("error_message", "Test failure")
        self.field_path = kwargs.get("field_path", "")
        self.actual_value = kwargs.get("actual_value", "")
        self.expected_value = kwargs.get("expected_value", "")


ctx_orm = build_context_from_orm(
    FakeInvoice(),
    [FakeValidation("IBR-132-AE", False, error_message="TRN bad")]
)
test("ORM bridge: invoice_number", ctx_orm.invoice_number == "INV-FAKE-001")
test("ORM bridge: seller_trn", ctx_orm.seller_trn == "100234567890003")
test("ORM bridge: 1 failed rule", len(ctx_orm.failed_rules) == 1)
test("ORM bridge: rule_id", ctx_orm.failed_rules[0].rule_id == "IBR-132-AE")
test("ORM bridge: seller_address", ctx_orm.seller_address.get("city") == "Dubai")


# ═══════════════════════════════════════════════════════════
# 13. REFERENCE DATA
# ═══════════════════════════════════════════════════════════
print("\n=== Reference Data ===")

test("7 emirates", len(VALID_SUBDIVISIONS) == 7)
test("DXB in subdivisions", "DXB" in VALID_SUBDIVISIONS)
test("bank transfer in payment means", "30" in VALID_PAYMENT_MEANS)
test("emirate map: DUBAI → DXB", EMIRATE_MAP["DUBAI"] == "DXB")
test("uom map: BOXES → BX", UOM_MAP["BOXES"] == "BX")
test("uom map: HOURS → HUR", UOM_MAP["HOURS"] == "HUR")


# ═══════════════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════════════
print(f"\n{'='*60}")
print(f"AI Exception Resolver v2 + LLM Provider Tests")
print(f"PASSED: {PASS}   FAILED: {FAIL}   TOTAL: {PASS + FAIL}")
print(f"{'='*60}")
if FAIL > 0:
    print(f"\n⚠  {FAIL} test(s) failed!")
    sys.exit(1)
else:
    print(f"\n✅ All {PASS} tests passed!")
    sys.exit(0)
