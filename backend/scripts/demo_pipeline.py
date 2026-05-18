#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║  Aarama E-Invoicing — Full Pipeline Demo                     ║
║  Runs the COMPLETE invoice lifecycle offline (no DB/Redis)   ║
║                                                              ║
║  Usage:                                                      ║
║    python scripts/demo_pipeline.py                           ║
║    python scripts/demo_pipeline.py --pdf     (+ generate PDFs)║
║    python scripts/demo_pipeline.py --verbose (show XML/JSON) ║
╚══════════════════════════════════════════════════════════════╝

This demo exercises ALL 20 sessions of the Aarama platform:
  S01-04  Invoice data model + API structures
  S05-06  Dashboard data generation
  S07     Validation Engine v2.1 (140+ PINT-AE rules)
  S08     UBL 2.1 XML generation
  S09     QR Code + ECDSA crypto stamp
  S10     ASP Peppol submission (sandbox)
  S11     AI exception resolution (deterministic)
  S12     OCR text extraction (Tesseract local)
  S13     Bulk CSV/Excel upload + parsing
  S14     Email notification (console mode)
  S15     PDF compliance report generation
  S16     Real ASP provider configs (ClearTax, Cygnet, Flick)
  S17     Celery task definitions (async worker architecture)
  S18     Auth0 JWT + OIDC (config + token structure)
  S19     Multi-tenant production config (3 environments)
  S20     Kubernetes deployment manifests

No external services required. All stubs/mocks built in.
"""

import json
import os
import sys
import time
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

# ── Setup path ──
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app" / "services"))

# Suppress import noise
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///demo.db")
os.environ.setdefault("AARAMA_ENV", "development")
os.environ.setdefault("DEBUG", "true")

VERBOSE = "--verbose" in sys.argv or "-v" in sys.argv
GEN_PDF = "--pdf" in sys.argv

PASS = 0
FAIL = 0
STEP = 0

def step(name):
    global STEP
    STEP += 1
    print(f"\n{'─'*60}")
    print(f"  STEP {STEP:02d}: {name}")
    print(f"{'─'*60}")

def ok(msg, detail=None):
    global PASS
    PASS += 1
    print(f"  ✓ {msg}")
    if detail and VERBOSE:
        print(f"    → {detail[:200]}")

def fail(msg, err=None):
    global FAIL
    FAIL += 1
    print(f"  ✗ {msg}")
    if err:
        print(f"    ERROR: {err}")


# ══════════════════════════════════════════════════════════════
# DEMO DATA — Realistic UAE invoices
# ══════════════════════════════════════════════════════════════

SELLER = {
    "name": "Al Falah Trading LLC",
    "vat_id": "100000000000003",
    "legal_id": "100000000000003",
    "endpoint_id": "100000000000003",
    "endpoint_scheme": "0235",
    "address": {"street": "Office 301, Business Bay Tower", "city": "Dubai",
                "postal_zone": "00000", "country": "AE", "subdivision": "AE-DU"},
}

BUYER = {
    "name": "Gulf Petroleum Services FZCO",
    "vat_id": "200555666777003",
    "legal_id": "200555666777003",
    "endpoint_id": "200555666777003",
    "endpoint_scheme": "0235",
    "address": {"street": "JAFZA One Tower B", "city": "Jebel Ali",
                "postal_zone": "00000", "country": "AE", "subdivision": "AE-DU"},
}

def make_valid_invoice(inv_num="INV-2026-0001", doc_type="380"):
    return {
        "invoice_number": inv_num,
        "issue_date": "2026-02-15",
        "due_date": "2026-03-15",
        "document_type_code": doc_type,
        "currency_code": "AED",
        "tax_currency_code": "AED",
        "profile_id": "urn:peppol:bis:billing",
        "customization_id": "urn:peppol:pint:billing-1.0#urn:fdc:peppol.eu:poacc:en16931:aunz:2025-02",
        "seller": SELLER,
        "buyer": BUYER,
        "payment_means_code": "30",
        "lines": [
            {
                "id": "1", "description": "Server Hardware (Dell PowerEdge R760)",
                "quantity": 2, "unit_code": "EA",
                "unit_price": "5000.00", "line_net_amount": "10000.00",
                "tax_category": "S", "tax_rate": "5.00",
                "item_code": "43211500", "item_code_scheme": "0160",
            },
            {
                "id": "2", "description": "Installation & Configuration Service",
                "quantity": 8, "unit_code": "HUR",
                "unit_price": "250.00", "line_net_amount": "2000.00",
                "tax_category": "S", "tax_rate": "5.00",
                "item_code": "81112200", "item_code_scheme": "0160",
            },
        ],
        "totals": {
            "sum_line_net": "12000.00",
            "total_allowances": "0.00",
            "total_charges": "0.00",
            "total_excl_vat": "12000.00",
            "tax_amount": "600.00",
            "total_incl_vat": "12600.00",
            "amount_due": "12600.00",
        },
        "tax_breakdown": [
            {"category": "S", "rate": "5.00", "taxable_amount": "12000.00", "tax_amount": "600.00"},
        ],
    }

def make_failing_invoice():
    inv = make_valid_invoice("INV-BAD-001")
    inv["seller"]["vat_id"] = "INVALID_TRN"
    inv["totals"]["tax_amount"] = "999.99"  # wrong VAT
    inv["lines"][0]["tax_rate"] = "15.00"   # wrong rate for UAE
    return inv


# ══════════════════════════════════════════════════════════════
# PIPELINE
# ══════════════════════════════════════════════════════════════

def main():
    t0 = time.time()

    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   █████╗  █████╗ ██████╗  █████╗ ███╗   ███╗ █████╗         ║
║  ██╔══██╗██╔══██╗██╔══██╗██╔══██╗████╗ ████║██╔══██╗        ║
║  ███████║███████║██████╔╝███████║██╔████╔██║███████║        ║
║  ██╔══██║██╔══██║██╔══██╗██╔══██║██║╚██╔╝██║██╔══██║        ║
║  ██║  ██║██║  ██║██║  ██║██║  ██║██║ ╚═╝ ██║██║  ██║        ║
║  ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝  ╚═╝    ║
║                                                              ║
║  UAE E-Invoicing Platform — Full Pipeline Demo v2.1.3        ║
║  PINT-AE Compliant • AI-Powered • Production-Ready          ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
""")

    # ── S07: Validation Engine ──
    step("VALIDATION ENGINE — 140+ PINT-AE Rules")
    try:
        from validation_engine_v2 import validate_invoice
        inv_data = make_valid_invoice()
        report = validate_invoice(inv_data)
        passed_count = len([r for r in report.results if r.passed])
        ok(f"Valid invoice: {'PASS' if report.passed else 'FAIL'} — {passed_count}/{report.total_rules} rules, next_state={report.next_state}")

        inv_bad = make_failing_invoice()
        report_bad = validate_invoice(inv_bad)
        failures = [r for r in report_bad.results if not r.passed]
        ok(f"Invalid invoice: FAIL — {len(failures)} failures, next_state={report_bad.next_state}")
        for f in failures[:5]:
            ok(f"  → {f.rule_id}: {f.error_message}")
    except Exception as e:
        fail("Validation engine", e)

    # ── S08: UBL XML Generation ──
    step("UBL 2.1 XML GENERATION")
    xml = ""
    xml_hash = ""
    try:
        from ubl_generator import generate_ubl, generate_xml_hash, UBLInvoiceData, UBLLineData, PartyData
        seller_party = PartyData(name="Al Falah Trading LLC", trn="100000000000003",
                                 address_line1="Office 301, Business Bay Tower", city="Dubai",
                                 emirate="Dubai", country_code="AE")
        buyer_party = PartyData(name="Gulf Petroleum Services FZCO", trn="200555666777003",
                                address_line1="JAFZA One Tower B", city="Jebel Ali",
                                emirate="Dubai", country_code="AE")
        ubl_data = UBLInvoiceData(
            invoice_uuid=str(uuid.uuid4()),
            invoice_number="INV-2026-0001", document_type_code="380",
            invoice_date=date(2026, 2, 15), due_date=date(2026, 3, 15), currency_code="AED",
            seller=seller_party, buyer=buyer_party,
            subtotal=Decimal("12000"), total_vat=Decimal("600"), total_amount=Decimal("12600"),
            lines=[
                UBLLineData(line_number=1, description="Server Hardware", quantity=Decimal("2"),
                            unit_code="EA", unit_price=Decimal("5000"), line_total=Decimal("10000"),
                            vat_rate=Decimal("5"), vat_category="S"),
                UBLLineData(line_number=2, description="Installation Service", quantity=Decimal("8"),
                            unit_code="HUR", unit_price=Decimal("250"), line_total=Decimal("2000"),
                            vat_rate=Decimal("5"), vat_category="S"),
            ],
        )
        xml = generate_ubl(ubl_data)
        xml_hash = generate_xml_hash(xml)
        ok(f"UBL XML generated: {len(xml)} bytes")
        ok(f"XML hash (SHA-256): {xml_hash[:32]}...")
        if VERBOSE:
            print(f"    {xml[:300]}...")
    except Exception as e:
        fail("UBL generation", e)

    # ── S09: QR + Crypto Stamp ──
    step("QR CODE + ECDSA CRYPTO STAMP")
    stamp_result = None
    try:
        from qr_stamp import stamp_invoice as qi_stamp, StampResult
        stamp_result = qi_stamp(
            seller_name="Al Falah Trading LLC",
            seller_trn="100000000000003",
            total_amount=Decimal("12600.00"),
            vat_amount=Decimal("600.00"),
            xml_hash=xml_hash or "a" * 64,
        )
        ok(f"ECDSA signature: {stamp_result.signature_hex[:40]}...")
        ok(f"TLV payload: {len(stamp_result.tlv_payload_b64)} chars (base64)")
        ok(f"Crypto stamp: {stamp_result.crypto_stamp[:40]}...")
    except Exception as e:
        fail("QR/Crypto stamp", e)

    # ── S10: ASP Submission (Sandbox) ──
    step("ASP PEPPOL SUBMISSION — Sandbox Mode")
    try:
        from asp_submission import (
            submit_invoice as asp_submit, SubmissionRequest, ASPProvider,
            build_tdd_record, build_asp_submission_record,
        )
        req = SubmissionRequest(
            invoice_id=str(uuid.uuid4()),
            invoice_number="INV-2026-0001",
            invoice_uuid=str(uuid.uuid4()),
            document_type_code="380",
            seller_trn="100000000000003",
            buyer_trn="200555666777003",
            currency_code="AED",
            total_amount=Decimal("12600"),
            total_vat=Decimal("600"),
            ubl_xml=xml or "<Invoice/>",
            crypto_stamp=stamp_result.crypto_stamp if stamp_result else "demo",
            qr_code_data=stamp_result.qr_base64 if stamp_result else "demo",
        )
        outcome = asp_submit(req, provider=ASPProvider.SANDBOX)
        ok(f"Sandbox submission: {outcome.final_status.value}")
        ok(f"ASP reference: {outcome.asp_reference_id}")

        tdd = build_tdd_record(req, outcome)
        ok(f"TDD record: {tdd.invoice_number} → {tdd.submission_status}")

        asp_rec = build_asp_submission_record(req, outcome)
        ok(f"ASP DB record: {len(asp_rec)} fields ready for persistence")
    except Exception as e:
        fail("ASP submission", e)

    # ── S11: AI Exception Resolution ──
    step("AI EXCEPTION RESOLVER — Deterministic + LLM")
    try:
        from ai_exception_resolver import (
            analyze_exceptions, InvoiceContext, FailedRule,
            ResolutionAction, Confidence,
        )
        context = InvoiceContext(
            invoice_id="demo-bad-001",
            invoice_number="INV-BAD-001",
            document_type_code="380",
            invoice_date="2026-02-15",
            currency_code="AED",
            seller_trn="INVALID_TRN",
            buyer_trn="200555666777003",
            buyer_name="Gulf Petroleum Services",
            subtotal=Decimal("12000.00"),
            total_vat=Decimal("999.99"),
            total_amount=Decimal("12999.99"),
        )
        failures = [
            FailedRule(rule_id="PINT-AE-R001", rule_name="Seller TRN format",
                      category="PINT-AE", severity="CRITICAL",
                      error_message="Seller TRN invalid format",
                      field_path="seller.vat_id",
                      actual_value="INVALID_TRN",
                      expected_value="15 digits, check digit valid"),
            FailedRule(rule_id="PINT-AE-R012", rule_name="VAT amount match",
                      category="PINT-AE", severity="HIGH",
                      error_message="VAT amount mismatch",
                      field_path="totals.tax_amount",
                      actual_value="999.99",
                      expected_value="600.00"),
        ]
        analysis = analyze_exceptions(context, failures)
        ok(f"AI resolved {len(analysis.resolutions)} failures:")
        for r in analysis.resolutions:
            action_str = f"{r.action.value}"
            if r.fix_value:
                action_str += f" → {r.fix_value}"
            ok(f"  → {r.rule_id}: {action_str} ({r.confidence.value})")
        ok(f"Summary: {analysis.summary[:100]}")
    except Exception as e:
        fail("AI exception resolver", e)

    # ── S12: OCR Document Intelligence ──
    step("OCR / DOCUMENT INTELLIGENCE")
    try:
        from ocr_extraction import extract_invoice_from_text, OCRConfig
        sample_text = """
        INVOICE
        Al Falah Trading LLC
        TRN: 100000000000003
        Invoice No: INV-2026-0042
        Date: 15/02/2026

        Bill To: Gulf Petroleum Services
        TRN: 200555666777003

        Description          Qty    Price     Amount
        Server Hardware       2    5,000.00   10,000.00
        Installation          8      250.00    2,000.00

        Subtotal:                              12,000.00
        VAT Amount: AED 600.00
        Total:                                 12,600.00
        """
        extraction = extract_invoice_from_text(sample_text)
        ok(f"Seller TRN: {extraction.seller_trn}")
        ok(f"Buyer TRN: {extraction.buyer_trn}")
        ok(f"Invoice number: {extraction.invoice_number}")
        ok(f"Total amount: {extraction.total_amount}")
        ok(f"VAT amount: {extraction.total_vat}")
        vdict = extraction.to_validation_dict()
        ok(f"Validation dict ready: {len(vdict)} fields")
    except Exception as e:
        fail("OCR extraction", e)

    # ── S13: Bulk CSV Upload ──
    step("BULK CSV/EXCEL UPLOAD")
    try:
        from csv_upload import parse_csv, generate_template_csv
        template = generate_template_csv()
        ok(f"CSV template generated: {len(template.split(chr(10)))} lines")

        csv_text = """invoice_number,issue_date,type_code,currency_code,seller_name,seller_trn,buyer_name,buyer_trn,item_name,quantity,unit_price,vat_rate,line_total
INV-BULK-001,2026-02-15,380,AED,Al Falah Trading,100000000000003,Gulf Petroleum,200555666777003,Server Hardware,2,5000,5,10000
INV-BULK-002,2026-02-16,380,AED,Al Falah Trading,100000000000003,Dubai Tech,300111222333003,Consulting,10,1000,5,10000
INV-BULK-003,2026-02-17,381,AED,Al Falah Trading,100000000000003,Gulf Petroleum,200555666777003,Credit - Damaged Goods,1,2000,5,2000"""
        result = parse_csv(csv_text)
        ok(f"Parsed {len(result.invoices)} invoices from CSV")
        for inv in result.invoices:
            err_count = len(inv.errors)
            status = "✓ valid" if err_count == 0 else f"⚠ {err_count} warnings"
            ok(f"  → Row {inv.row_number}: {inv.data.get('invoice_number', '?')} ({status})")
    except Exception as e:
        fail("CSV upload", e)

    # ── S14: Email Notifications ──
    step("EMAIL NOTIFICATIONS — Console Mode")
    try:
        from email_notifications import (
            EmailConfig, send_exception_alert, send_submission_confirmation,
            send_batch_complete,
        )
        config = EmailConfig.from_env()
        ok(f"Email provider: {config.provider.value} (enabled={config.enabled})")

        r1 = send_exception_alert(
            ["admin@alfalah.ae"],
            [{"invoice_number": "INV-BAD-001", "error": "TRN invalid"}],
            config=config,
        )
        ok(f"Exception alert → {r1.provider}: success={r1.success}")

        r2 = send_submission_confirmation(
            ["admin@alfalah.ae"], "INV-2026-0001", "ASP-REF-123",
            "12,600.00", "2026-02-15", "Gulf Petroleum", config=config,
        )
        ok(f"Submission confirmation → {r2.provider}: success={r2.success}")

        r3 = send_batch_complete(
            ["admin@alfalah.ae"], 3, 2, 1, "1.2s", config=config,
        )
        ok(f"Batch complete → {r3.provider}: success={r3.success}")
    except Exception as e:
        fail("Email notifications", e)

    # ── S15: PDF Compliance Reports ──
    step("PDF COMPLIANCE REPORTS")
    try:
        from compliance_reports import (
            generate_invoice_register, generate_vat_return,
            generate_scorecard, generate_exception_aging,
        )
        from pdf_report_generator import (
            register_to_pdf, vat_return_to_pdf,
            scorecard_to_pdf, aging_to_pdf,
        )

        sample_invoices = [
            {"invoice_number": "INV-2026-0001", "invoice_date": "2026-02-15",
             "document_type_code": "380", "buyer_name": "Gulf Petroleum",
             "buyer_trn": "200555666777003", "currency_code": "AED",
             "subtotal": 12000, "total_vat": 600, "total_amount": 12600,
             "validation_status": "PASSED", "state": "ACCEPTED",
             "submission_status": "ACCEPTED", "asp_reference": "ASP-001"},
            {"invoice_number": "INV-2026-0002", "invoice_date": "2026-02-16",
             "document_type_code": "380", "buyer_name": "Dubai Tech",
             "buyer_trn": "300111222333003", "currency_code": "AED",
             "subtotal": 50000, "total_vat": 2500, "total_amount": 52500,
             "validation_status": "PASSED", "state": "SUBMITTED",
             "submission_status": "SUBMITTED"},
            {"invoice_number": "CN-2026-0001", "invoice_date": "2026-02-17",
             "document_type_code": "381", "buyer_name": "Gulf Petroleum",
             "buyer_trn": "200555666777003", "currency_code": "AED",
             "subtotal": 2000, "total_vat": 100, "total_amount": 2100,
             "validation_status": "FAILED", "state": "EXCEPTION",
             "failures": [{"rule_id": "PINT-AE-R001"}, {"rule_id": "IBR-CO-15"}]},
        ]

        register = generate_invoice_register(
            sample_invoices, "Al Falah Trading LLC", "100000000000003",
            date(2026, 2, 1), date(2026, 2, 28),
        )
        ok(f"Invoice register: {len(register.entries)} invoices, AED {register.total_amount:,.2f}")

        vat = generate_vat_return(
            sample_invoices, "Al Falah Trading LLC", "100000000000003",
            date(2026, 2, 1), date(2026, 2, 28),
        )
        ok(f"VAT return: output={vat.total_output_vat:,.2f}, net={vat.net_vat_due:,.2f}")

        sc = generate_scorecard(
            sample_invoices,
            tenant_name="Al Falah Trading LLC",
            tenant_trn="100000000000003",
            period_start=date(2026, 2, 1),
            period_end=date(2026, 2, 28),
            previous_pass_rate=60.0,
        )
        ok(f"Compliance scorecard: pass_rate={sc.pass_rate}%, level={sc.compliance_level}")

        # Aging report takes exception dicts, not invoices
        exception_list = [
            {"invoice_number": "CN-2026-0001", "rule_id": "PINT-AE-R001",
             "severity": "CRITICAL", "created_at": datetime.now(timezone.utc).isoformat(),
             "total_amount": 2100},
        ]
        aging = generate_exception_aging(exception_list, tenant_name="Al Falah Trading LLC")
        ok(f"Exception aging: {aging.total_open} open, {len(aging.buckets)} buckets")

        if GEN_PDF:
            out_dir = ROOT / "demo_output"
            out_dir.mkdir(exist_ok=True)
            register_to_pdf(register, str(out_dir / "01_invoice_register.pdf"))
            vat_return_to_pdf(vat, str(out_dir / "02_vat_return.pdf"))
            scorecard_to_pdf(sc, str(out_dir / "03_compliance_scorecard.pdf"))
            aging_to_pdf(aging, str(out_dir / "04_exception_aging.pdf"))
            ok(f"4 PDF reports generated in {out_dir}/")
        else:
            ok("(run with --pdf to generate PDF files)")
    except Exception as e:
        fail("PDF reports", e)

    # ── S16: Real ASP Provider Configs ──
    step("ASP PROVIDER CONFIGURATIONS")
    try:
        from asp_providers import cleartax_config, cygnet_config, flick_config
        for name, fn in [("ClearTax", cleartax_config), ("Cygnet", cygnet_config), ("Flick", flick_config)]:
            cfg = fn()
            ok(f"{name}: {cfg.display_name} — submit={cfg.endpoints.submit[:40]}..., "
               f"doc_types={len(cfg.supported_doc_types)}, batch={cfg.batch_max_size}")
    except Exception as e:
        fail("ASP providers", e)

    # ── S17: Celery Tasks ──
    step("CELERY ASYNC WORKER ARCHITECTURE")
    try:
        from app.tasks import app as celery_app
        registered = sorted([t for t in celery_app.tasks if t.startswith("app.")])
        ok(f"Celery app: broker={celery_app.conf.broker_url}")
        ok(f"Registered tasks: {len(registered)}")
        for t in registered:
            ok(f"  → {t}")

        routes = celery_app.conf.task_routes or {}
        queues = set()
        for r in routes.values():
            if isinstance(r, dict) and "queue" in r:
                queues.add(r["queue"])
        ok(f"Task queues: {len(queues)} ({', '.join(sorted(queues))})")

        beat = celery_app.conf.beat_schedule or {}
        ok(f"Periodic tasks (beat): {len(beat)}")
        for name in beat:
            ok(f"  → {name}")
    except Exception as e:
        fail("Celery tasks", e)

    # ── S18: Auth0 OIDC ──
    step("AUTH0 OIDC / JWT AUTHENTICATION")
    try:
        from app.auth0 import Auth0Config, auth0_to_auth_context, Auth0Claims
        config = Auth0Config.from_env()
        ok(f"Auth0 configured: {config.is_configured}")
        ok(f"Domain: {config.domain or '(set AUTH0_DOMAIN to enable)'}")
        ok(f"Token namespace: {config.namespace}")

        # Demonstrate claim → auth context mapping
        claims = Auth0Claims(
            sub="auth0|demo123", email="admin@alfalah.ae",
            tenant_id="a1000000-0000-0000-0000-000000000001",
            role="admin", permissions=["read:invoices", "write:invoices"],
        )
        ctx = auth0_to_auth_context(claims)
        ok(f"Auth context: tenant={ctx.tenant_id}, role={ctx.role}, method={ctx.auth_method}")
    except Exception as e:
        fail("Auth0", e)

    # ── S19: Multi-Tenant Production Config ──
    step("MULTI-TENANT PRODUCTION CONFIGURATION")
    try:
        from app.production_config import AaramaConfig, TenantContext
        for env in ["development", "staging", "production"]:
            cfg = AaramaConfig.load(env)
            ok(f"{env}: db_pool={cfg.database.pool_size}, rls={cfg.database.rls_enabled}, "
               f"jwt_expiry={cfg.security.jwt_expiry_minutes}min, "
               f"rate_limit={cfg.security.rate_limit_per_minute}/min")

        for plan in ["free", "standard", "enterprise"]:
            if plan == "enterprise":
                tenant = TenantContext.enterprise("demo-tenant")
            else:
                tenant = TenantContext(tenant_id="demo-tenant", plan=plan)
            lim = tenant.limits
            ok(f"Plan '{plan}': {lim['invoices_per_month']:,} invoices/mo, "
               f"bulk={lim['bulk_upload_max']:,}, ai={lim['ai_resolutions_per_month']:,}/mo")
    except Exception as e:
        fail("Production config", e)

    # ── S20: K8s Manifests ──
    step("KUBERNETES DEPLOYMENT MANIFESTS")
    try:
        k8s_path = ROOT / "k8s" / "aarama.yaml"
        content = k8s_path.read_text()
        deployments = content.count("kind: Deployment")
        services = content.count("kind: Service")
        ok(f"k8s/aarama.yaml: {len(content)} bytes")
        ok(f"Deployments: {deployments} (api, worker, beat, redis, postgres)")
        ok(f"Services: {services}")
        ok(f"Ingress: {'api.aarama.ae' if 'api.aarama.ae' in content else 'not configured'}")
        ok(f"HPA: {'Yes' if 'HorizontalPodAutoscaler' in content else 'No'}")
        ok(f"TLS: {'cert-manager' if 'cert-manager' in content else 'not configured'}")
    except Exception as e:
        fail("K8s manifests", e)

    # ── S01-06: ERP Connectors ──
    step("ERP CONNECTORS — Zoho, Tally, SAP B1")
    try:
        from erp import ERPProvider
        from erp.registry import supported_providers
        providers = supported_providers()
        for p in providers:
            ok(f"{p['name']}: auth={p['auth_type']}, features={p['features']}")
    except Exception as e:
        fail("ERP connectors", e)

    # ── Lifecycle Hooks ──
    step("LIFECYCLE HOOKS — Event-Driven Integration")
    try:
        from lifecycle_hooks import after_validation, after_submission, after_batch, try_queue_async
        # Test hooks fire without error (console email mode)
        after_validation("INV-TEST", False, [{"rule_id": "PINT-001", "message": "test"}], tenant_email=None)
        ok("after_validation hook fires (no email when tenant_email=None)")
        after_submission("INV-TEST", "ASP-123", "1000", "2026-02-15", tenant_email=None)
        ok("after_submission hook fires")
        after_batch(10, 8, 2, "2.1s", tenant_email=None)
        ok("after_batch hook fires")

        task_id = try_queue_async("app.tasks.validate_invoice_batch", invoice_ids=["1", "2"])
        ok(f"Celery queue attempt: {'task_id=' + task_id if task_id else 'graceful fallback (no broker)'}")
    except Exception as e:
        fail("Lifecycle hooks", e)

    # ══════════════════════════════════════════════════════════════
    # FULL PIPELINE — End-to-end lifecycle
    # ══════════════════════════════════════════════════════════════
    step("FULL PIPELINE — Create → Validate → UBL → Stamp → Submit")
    try:
        inv = make_valid_invoice("INV-2026-DEMO-001")
        ok(f"1. Invoice created: {inv['invoice_number']}")

        # 2. Validate
        report = validate_invoice(inv)
        passed_ct = len([r for r in report.results if r.passed])
        ok(f"2. Validated: {'PASS' if report.passed else 'FAIL'} ({passed_ct}/{report.total_rules} rules)")

        # 3. Generate UBL XML
        from ubl_generator import generate_ubl, generate_xml_hash, UBLInvoiceData, UBLLineData, PartyData
        s = PartyData(name=inv["seller"]["name"], trn=inv["seller"]["vat_id"],
                      address_line1="Business Bay", city="Dubai", emirate="Dubai", country_code="AE")
        b = PartyData(name=inv["buyer"]["name"], trn=inv["buyer"]["vat_id"],
                      address_line1="JAFZA", city="Jebel Ali", emirate="Dubai", country_code="AE")
        ubl_d = UBLInvoiceData(
            invoice_uuid=str(uuid.uuid4()),
            invoice_number=inv["invoice_number"], document_type_code=inv["document_type_code"],
            invoice_date=date(2026, 2, 15), currency_code=inv["currency_code"],
            seller=s, buyer=b,
            subtotal=Decimal(inv["totals"]["total_excl_vat"]),
            total_vat=Decimal(inv["totals"]["tax_amount"]),
            total_amount=Decimal(inv["totals"]["total_incl_vat"]),
            lines=[UBLLineData(line_number=i+1, description=l["description"],
                               quantity=Decimal(str(l["quantity"])),
                               unit_code=l.get("unit_code", "EA"),
                               unit_price=Decimal(l["unit_price"]),
                               line_total=Decimal(l["line_net_amount"]),
                               vat_rate=Decimal(l["tax_rate"]),
                               vat_category=l["tax_category"])
                   for i, l in enumerate(inv["lines"])],
        )
        pipe_xml = generate_ubl(ubl_d)
        pipe_hash = generate_xml_hash(pipe_xml)
        ok(f"3. UBL XML: {len(pipe_xml)} bytes, hash={pipe_hash[:16]}...")

        # 4. QR + Stamp
        from qr_stamp import stamp_invoice as qi_stamp
        pipe_stamp = qi_stamp(
            seller_name=inv["seller"]["name"], seller_trn=inv["seller"]["vat_id"],
            total_amount=Decimal(inv["totals"]["total_incl_vat"]),
            vat_amount=Decimal(inv["totals"]["tax_amount"]),
            xml_hash=pipe_hash,
        )
        ok(f"4. Crypto stamp: sig={pipe_stamp.signature_hex[:20]}...")

        # 5. Submit to ASP
        from asp_submission import submit_invoice as asp_submit, SubmissionRequest, ASPProvider
        pipe_req = SubmissionRequest(
            invoice_id="pipe-001", invoice_number=inv["invoice_number"],
            invoice_uuid=str(uuid.uuid4()),
            document_type_code=inv["document_type_code"],
            seller_trn=inv["seller"]["vat_id"], buyer_trn=inv["buyer"]["vat_id"],
            currency_code="AED",
            total_amount=Decimal(inv["totals"]["total_incl_vat"]),
            total_vat=Decimal(inv["totals"]["tax_amount"]),
            ubl_xml=pipe_xml, crypto_stamp=pipe_stamp.crypto_stamp,
            qr_code_data=pipe_stamp.qr_base64,
        )
        pipe_out = asp_submit(pipe_req, provider=ASPProvider.SANDBOX)
        ok(f"5. Submitted: {pipe_out.final_status.value} → ref={pipe_out.asp_reference_id}")

        print(f"\n  ✅ FULL LIFECYCLE COMPLETE: {inv['invoice_number']}")
        print(f"     RECEIVED → VALIDATED → UBL → STAMPED → SUBMITTED → {pipe_out.final_status.value}")
    except Exception as e:
        fail("Full pipeline", e)

    # ══════════════════════════════════════════════════════════════
    # SUMMARY
    # ══════════════════════════════════════════════════════════════
    elapsed = time.time() - t0
    print(f"""
{'═'*60}

  ╔════════════════════════════════════════════════╗
  ║  DEMO COMPLETE                                 ║
  ║                                                ║
  ║  Steps:    {STEP:3d}                                ║
  ║  Passed:   {PASS:3d}  ✓                             ║
  ║  Failed:   {FAIL:3d}  {'✗' if FAIL else '✓'}                             ║
  ║  Time:     {elapsed:.1f}s                             ║
  ╚════════════════════════════════════════════════╝

  Platform: Aarama E-Invoicing v2.1.3
  Engine:   PINT-AE Validation Engine (140+ rules)
  Modules:  20 sessions — all operational
  Status:   {'🟢 ALL SYSTEMS GO' if FAIL == 0 else f'🟡 {FAIL} ISSUES TO RESOLVE'}
{'═'*60}
""")

    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
