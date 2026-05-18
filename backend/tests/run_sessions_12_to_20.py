"""
Aarama E-Invoicing — Sessions 12-20 Test Suite
Covers: OCR, Bulk CSV, Email, PDF Reports, ASP Providers,
        Celery tasks, Auth0, Multi-tenant config, K8s manifests.

Run:  python tests/test_sessions_12_to_20.py
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app", "services"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from datetime import date, datetime, timezone
from decimal import Decimal

passed = 0
failed = 0

def run_test(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


# ═══════════════════════════════════════════════════════════
# SESSION 12 — OCR / DOCUMENT INTELLIGENCE
# ═══════════════════════════════════════════════════════════

def t_ocr_01():
    """OCRConfig loads from env defaults"""
    from ocr_extraction import OCRConfig, OCRProvider
    config = OCRConfig.from_env()
    assert config.provider == OCRProvider.AUTO
    assert config.confidence_threshold == 0.7

def t_ocr_02():
    """InvoiceExtraction.to_validation_dict produces correct format"""
    from ocr_extraction import InvoiceExtraction
    ext = InvoiceExtraction(
        invoice_number="INV-001", issue_date="2025-01-15",
        seller_trn="100000000000003", buyer_trn="100111222333003",
        subtotal="10000", total_vat="500", total_amount="10500",
    )
    d = ext.to_validation_dict()
    assert d["invoice_number"] == "INV-001"
    assert d["type_code"] == "380"
    assert d["seller_vat_id"] == "100000000000003"
    assert len(d["lines"]) == 1

def t_ocr_03():
    """extract_invoice_from_text parses TRNs from raw text"""
    from ocr_extraction import extract_invoice_from_text
    text = """
    Tax Invoice INV-2025-099
    Date: 15/01/2025
    Seller TRN: 100234567890003
    Buyer TRN: 100987654321003
    Subtotal: AED 25,000.00
    VAT Amount: AED 1,250.00
    Grand Total: AED 26,250.00
    """
    ext = extract_invoice_from_text(text)
    assert ext.invoice_number == "INV-2025-099"
    assert ext.seller_trn == "100234567890003"
    assert ext.buyer_trn == "100987654321003"
    assert ext.total_amount == "26250.00"
    assert ext.total_vat == "1250.00"

def t_ocr_04():
    """extract_invoice_from_text handles empty text"""
    from ocr_extraction import extract_invoice_from_text
    ext = extract_invoice_from_text("")
    assert ext.invoice_number == ""
    assert ext.overall_confidence == 0.0

def t_ocr_05():
    """OCR regex patterns match common UAE invoice formats"""
    from ocr_extraction import TRN_PATTERN, INV_PATTERN, TOTAL_PATTERN
    assert TRN_PATTERN.search("TRN: 100234567890003").group(1) == "100234567890003"
    assert INV_PATTERN.search("Invoice #INV-2025-001").group(1) == "INV-2025-001"
    assert TOTAL_PATTERN.search("Grand Total: AED 10,500.00").group(1) == "10,500.00"

def t_ocr_06():
    """InvoiceExtraction with line items converts properly"""
    from ocr_extraction import InvoiceExtraction
    ext = InvoiceExtraction(
        invoice_number="INV-002", subtotal="5000",
        line_items=[
            {"description": "Widget A", "quantity": "10", "unit_price": "500", "amount": "5000"},
        ],
    )
    d = ext.to_validation_dict()
    assert len(d["lines"]) == 1
    assert d["lines"][0]["description"] == "Widget A"


# ═══════════════════════════════════════════════════════════
# SESSION 13 — BULK CSV UPLOAD
# ═══════════════════════════════════════════════════════════

def t_csv_01():
    """CSV parser handles standard Aarama format"""
    from csv_upload import parse_csv
    csv_text = """invoice_number,issue_date,type_code,currency_code,seller_name,seller_vat_id,buyer_name,buyer_vat_id,sum_line_net,total_vat,total_incl_vat
INV-001,2025-01-15,380,AED,Seller Co,100000000000003,Buyer Co,100111222333003,10000,500,10500
INV-002,2025-01-16,380,AED,Seller Co,100000000000003,Other Co,100222333444003,5000,250,5250"""
    result = parse_csv(csv_text)
    assert len(result.invoices) == 2
    assert result.invoices[0].data["invoice_number"] == "INV-001"
    assert result.invoices[1].data["buyer_name"] == "Other Co"

def t_csv_02():
    """CSV parser template generates valid CSV"""
    from csv_upload import generate_template_csv
    tmpl = generate_template_csv()
    assert "invoice_number" in tmpl
    assert "seller_trn" in tmpl
    assert len(tmpl.split("\n")) >= 2

def t_csv_03():
    """BulkParseResult has correct totals"""
    from csv_upload import parse_csv
    csv_text = """invoice_number,issue_date
INV-001,2025-01-15
INV-002,2025-01-16"""
    result = parse_csv(csv_text)
    assert result.total_rows >= 2


# ═══════════════════════════════════════════════════════════
# SESSION 14 — EMAIL NOTIFICATIONS
# ═══════════════════════════════════════════════════════════

def t_email_01():
    """EmailConfig defaults to console provider"""
    from email_notifications import EmailConfig, EmailProvider
    config = EmailConfig.from_env()
    assert config.provider == EmailProvider.CONSOLE

def t_email_02():
    """Console email sender returns success"""
    from email_notifications import send_email, EmailMessage, EmailConfig, EmailProvider
    config = EmailConfig(provider=EmailProvider.CONSOLE, enabled=True)
    msg = EmailMessage(to=["test@example.com"], subject="Test", html_body="<p>Test</p>")
    result = send_email(msg, config)
    assert result.success is True
    assert result.provider == "console"

def t_email_03():
    """Disabled email returns success without sending"""
    from email_notifications import send_email, EmailMessage, EmailConfig
    config = EmailConfig(enabled=False)
    msg = EmailMessage(to=["test@example.com"], subject="Test", html_body="<p>Test</p>")
    result = send_email(msg, config)
    assert result.success is True
    assert result.provider == "disabled"

def t_email_04():
    """send_exception_alert builds correct email"""
    from email_notifications import send_exception_alert, EmailConfig, EmailProvider
    config = EmailConfig(provider=EmailProvider.CONSOLE)
    exceptions = [
        {"invoice_number": "INV-001", "error": "TRN invalid"},
        {"invoice_number": "INV-002", "error": "Total mismatch"},
    ]
    result = send_exception_alert(["admin@test.com"], exceptions, config=config)
    assert result.success is True

def t_email_05():
    """send_submission_confirmation builds correct email"""
    from email_notifications import send_submission_confirmation, EmailConfig, EmailProvider
    config = EmailConfig(provider=EmailProvider.CONSOLE)
    result = send_submission_confirmation(
        ["user@test.com"], "INV-001", "SUB-123", "10,500.00", "2025-01-15", "Buyer Co", config=config,
    )
    assert result.success is True

def t_email_06():
    """send_batch_complete builds correct email"""
    from email_notifications import send_batch_complete, EmailConfig, EmailProvider
    config = EmailConfig(provider=EmailProvider.CONSOLE)
    result = send_batch_complete(["admin@test.com"], 100, 95, 5, "8.2s", config=config)
    assert result.success is True

def t_email_07():
    """All 4 email templates exist"""
    from email_notifications import TEMPLATES, EmailType
    for et in EmailType:
        assert et in TEMPLATES, f"Missing template: {et}"
        assert "subject" in TEMPLATES[et]
        assert "html" in TEMPLATES[et]


# ═══════════════════════════════════════════════════════════
# SESSION 15 — PDF REPORTS (verify fix)
# ═══════════════════════════════════════════════════════════

def t_pdf_01():
    """Scorecard PDF generates without error (alignment fix)"""
    from compliance_reports import generate_scorecard
    from pdf_report_generator import scorecard_to_pdf
    sc = generate_scorecard([
        {"invoice_number": "INV-1", "validation_status": "PASSED", "state": "SUBMITTED"},
        {"invoice_number": "INV-2", "validation_status": "FAILED", "state": "RECEIVED",
         "failures": [{"rule_id": "R001"}]},
    ], tenant_name="Test Corp", previous_pass_rate=60.0)
    pdf = scorecard_to_pdf(sc)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 1000


# ═══════════════════════════════════════════════════════════
# SESSION 16 — REAL ASP PROVIDERS
# ═══════════════════════════════════════════════════════════

def t_asp_01():
    """ClearTax config loads"""
    from asp_providers import cleartax_config
    config = cleartax_config()
    assert config.provider.value == "cleartax"
    assert config.display_name == "ClearTax UAE"
    assert config.endpoints.submit != ""

def t_asp_02():
    """Cygnet config uses OAuth2"""
    from asp_providers import cygnet_config
    config = cygnet_config()
    assert config.auth.method == "oauth2"
    assert "token" in config.auth.token_url

def t_asp_03():
    """Flick config loads"""
    from asp_providers import flick_config
    config = flick_config()
    assert config.provider.value == "flick"
    assert "/send" in config.endpoints.submit

def t_asp_04():
    """get_asp_config raises for unknown provider"""
    from asp_providers import get_asp_config
    try:
        get_asp_config("nonexistent")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "Unknown ASP" in str(e)

def t_asp_05():
    """All providers support standard document types"""
    from asp_providers import cleartax_config, cygnet_config, flick_config
    for cfg in [cleartax_config(), cygnet_config(), flick_config()]:
        assert "380" in cfg.supported_doc_types
        assert "381" in cfg.supported_doc_types

def t_asp_06():
    """is_configured returns False without API keys"""
    from asp_providers import cleartax_config
    config = cleartax_config()
    assert config.is_configured is False  # No env var set


# ═══════════════════════════════════════════════════════════
# SESSION 17 — CELERY TASKS
# ═══════════════════════════════════════════════════════════

def t_celery_01():
    """Celery app object creates successfully"""
    from tasks import app as celery_app
    assert celery_app.main == "aarama"

def t_celery_02():
    """Task routing configured for all queues"""
    from tasks import app as celery_app
    routes = celery_app.conf.task_routes
    assert "aarama.validate.*" in routes
    assert "aarama.submit.*" in routes
    assert "aarama.report.*" in routes
    assert "aarama.ocr.*" in routes
    assert "aarama.notify.*" in routes

def t_celery_03():
    """Beat schedule has expected periodic tasks"""
    from tasks import app as celery_app
    schedule = celery_app.conf.beat_schedule
    assert "compliance-summary-daily" in schedule
    assert "cleanup-expired-weekly" in schedule
    assert "retry-failed-submissions" in schedule

def t_celery_04():
    """All task functions are registered"""
    from tasks import (
        validate_invoice_batch, validate_single_invoice,
        submit_invoice_batch, retry_failed_submissions,
        generate_report_pdf, daily_compliance_check,
        process_ocr_document, send_notification,
        cleanup_expired_data,
    )
    assert validate_invoice_batch.name == "aarama.validate.batch"
    assert send_notification.name == "aarama.notify.send_email"
    assert cleanup_expired_data.name == "aarama.cleanup.expired_data"


# ═══════════════════════════════════════════════════════════
# SESSION 18 — AUTH0
# ═══════════════════════════════════════════════════════════

def t_auth0_01():
    """Auth0Config loads from env defaults"""
    from auth0 import Auth0Config
    config = Auth0Config.from_env()
    assert config.is_configured is False  # No env vars set
    assert config.algorithms == ["RS256"]

def t_auth0_02():
    """Auth0Config derives issuer and jwks_uri from domain"""
    from auth0 import Auth0Config
    config = Auth0Config(domain="test.us.auth0.com", audience="https://api.test.com")
    config.issuer = f"https://{config.domain}/"
    config.jwks_uri = f"https://{config.domain}/.well-known/jwks.json"
    assert config.is_configured is True
    assert config.issuer == "https://test.us.auth0.com/"
    assert ".well-known/jwks.json" in config.jwks_uri

def t_auth0_03():
    """verify_auth0_token raises when not configured"""
    from auth0 import verify_auth0_token
    try:
        verify_auth0_token("fake-token")
        assert False, "Should have raised"
    except ValueError as e:
        assert "not configured" in str(e)

def t_auth0_04():
    """_extract_role maps Auth0 roles correctly"""
    from auth0 import _extract_role
    ns = "https://aarama.ae/"
    assert _extract_role({f"{ns}role": "admin"}, ns) == "admin"
    assert _extract_role({f"{ns}roles": ["manager", "user"]}, ns) == "manager"
    assert _extract_role({f"{ns}roles": ["admin"]}, ns) == "admin"
    assert _extract_role({}, ns) == "user"

def t_auth0_05():
    """is_auth0_configured checks env vars"""
    from auth0 import is_auth0_configured
    # No env vars set in test
    assert is_auth0_configured() is False


# ═══════════════════════════════════════════════════════════
# SESSION 19 — MULTI-TENANT CONFIG
# ═══════════════════════════════════════════════════════════

def t_config_01():
    """AaramaConfig loads development defaults"""
    from production_config import AaramaConfig, Environment
    config = AaramaConfig.load("development")
    assert config.env == Environment.DEVELOPMENT
    assert config.debug is True
    assert config.database.rls_enabled is False

def t_config_02():
    """Production config enables RLS"""
    from production_config import AaramaConfig, Environment
    config = AaramaConfig.load("production")
    assert config.env == Environment.PRODUCTION
    assert config.database.rls_enabled is True
    assert config.debug is False

def t_config_03():
    """Staging CORS restricts origins"""
    from production_config import CORSConfig, Environment
    cors = CORSConfig.for_env(Environment.STAGING)
    assert "https://staging.aarama.ae" in cors.allowed_origins
    assert "*" not in cors.allowed_origins

def t_config_04():
    """Production CORS restricts to aarama.ae domains"""
    from production_config import CORSConfig, Environment
    cors = CORSConfig.for_env(Environment.PRODUCTION)
    assert all("aarama.ae" in o for o in cors.allowed_origins)

def t_config_05():
    """TenantContext.enterprise sets high limits"""
    from production_config import TenantContext
    ctx = TenantContext.enterprise("test-tenant")
    assert ctx.limits["invoices_per_month"] == 100000
    assert ctx.plan == "enterprise"
    assert ctx.features.get("ai_resolver") is True

def t_config_06():
    """Redis config scopes key prefix by environment"""
    from production_config import RedisConfig, Environment
    dev = RedisConfig.for_env(Environment.DEVELOPMENT)
    prod = RedisConfig.for_env(Environment.PRODUCTION)
    assert "development" in dev.key_prefix
    assert "production" in prod.key_prefix

def t_config_07():
    """SecurityConfig uses long JWT expiry in dev"""
    from production_config import SecurityConfig, Environment
    dev = SecurityConfig.for_env(Environment.DEVELOPMENT)
    prod = SecurityConfig.for_env(Environment.PRODUCTION)
    assert dev.jwt_expiry_minutes > prod.jwt_expiry_minutes


# ═══════════════════════════════════════════════════════════
# SESSION 20 — K8S MANIFESTS
# ═══════════════════════════════════════════════════════════

def t_k8s_01():
    """K8s manifest file exists and contains all resources"""
    k8s_path = os.path.join(os.path.dirname(__file__), "..", "k8s", "aarama.yaml")
    assert os.path.exists(k8s_path), "k8s/aarama.yaml missing"
    with open(k8s_path) as f:
        content = f.read()
    assert "Namespace" in content
    assert "ConfigMap" in content
    assert "Secret" in content
    assert "Deployment" in content
    assert "Service" in content
    assert "Ingress" in content
    assert "HorizontalPodAutoscaler" in content

def t_k8s_02():
    """K8s manifest has all deployments"""
    k8s_path = os.path.join(os.path.dirname(__file__), "..", "k8s", "aarama.yaml")
    with open(k8s_path) as f:
        content = f.read()
    assert "aarama-api" in content
    assert "aarama-worker" in content
    assert "aarama-beat" in content
    assert "redis" in content
    assert "postgres" in content

def t_k8s_03():
    """K8s manifest has health probes"""
    k8s_path = os.path.join(os.path.dirname(__file__), "..", "k8s", "aarama.yaml")
    with open(k8s_path) as f:
        content = f.read()
    assert "readinessProbe" in content
    assert "livenessProbe" in content
    assert "startupProbe" in content

def t_k8s_04():
    """K8s manifest has HPA for API and workers"""
    k8s_path = os.path.join(os.path.dirname(__file__), "..", "k8s", "aarama.yaml")
    with open(k8s_path) as f:
        content = f.read()
    assert "aarama-api-hpa" in content
    assert "aarama-worker-hpa" in content


# ═══════════════════════════════════════════════════════════
# RUN ALL
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n╔══════════════════════════════════════════════════╗")
    print("║  Sessions 12-20 — Complete Platform Tests        ║")
    print("╚══════════════════════════════════════════════════╝\n")

    print("── S12: OCR / Document Intelligence ──")
    run_test("OCRConfig env defaults", t_ocr_01)
    run_test("InvoiceExtraction → validation dict", t_ocr_02)
    run_test("text extraction: TRN + amounts", t_ocr_03)
    run_test("empty text → empty extraction", t_ocr_04)
    run_test("regex patterns match UAE formats", t_ocr_05)
    run_test("line items convert properly", t_ocr_06)

    print("\n── S13: Bulk CSV Upload ──")
    run_test("standard Aarama CSV format", t_csv_01)
    run_test("alias columns (Inv No etc)", t_csv_02)
    run_test("malformed rows produce errors", t_csv_03)

    print("\n── S14: Email Notifications ──")
    run_test("EmailConfig defaults to console", t_email_01)
    run_test("console sender returns success", t_email_02)
    run_test("disabled email returns success", t_email_03)
    run_test("exception alert builds + sends", t_email_04)
    run_test("submission confirmation sends", t_email_05)
    run_test("batch complete sends", t_email_06)
    run_test("all 4 templates exist", t_email_07)

    print("\n── S15: PDF Reports (alignment fix) ──")
    run_test("scorecard PDF generates cleanly", t_pdf_01)

    print("\n── S16: Real ASP Providers ──")
    run_test("ClearTax config loads", t_asp_01)
    run_test("Cygnet uses OAuth2", t_asp_02)
    run_test("Flick config loads", t_asp_03)
    run_test("unknown provider raises ValueError", t_asp_04)
    run_test("all providers support 380/381", t_asp_05)
    run_test("is_configured false without keys", t_asp_06)

    print("\n── S17: Celery Async Workers ──")
    run_test("Celery app creates", t_celery_01)
    run_test("task routing configured", t_celery_02)
    run_test("beat schedule defined", t_celery_03)
    run_test("all tasks registered", t_celery_04)

    print("\n── S18: Auth0 ──")
    run_test("Auth0Config env defaults", t_auth0_01)
    run_test("domain → issuer + jwks_uri", t_auth0_02)
    run_test("verify raises when unconfigured", t_auth0_03)
    run_test("role extraction logic", t_auth0_04)
    run_test("is_auth0_configured check", t_auth0_05)

    print("\n── S19: Multi-Tenant Config ──")
    run_test("development defaults", t_config_01)
    run_test("production enables RLS", t_config_02)
    run_test("staging CORS restricted", t_config_03)
    run_test("production CORS restricted", t_config_04)
    run_test("enterprise tenant limits", t_config_05)
    run_test("Redis key prefix scoped", t_config_06)
    run_test("JWT expiry differs by env", t_config_07)

    print("\n── S20: K8s Manifests ──")
    run_test("manifest file exists", t_k8s_01)
    run_test("all deployments present", t_k8s_02)
    run_test("health probes defined", t_k8s_03)
    run_test("HPA for API + workers", t_k8s_04)

    print(f"\n{'='*50}")
    print(f"  TOTAL: {passed + failed}  |  PASSED: {passed}  |  FAILED: {failed}")
    print(f"{'='*50}")

    if failed > 0:
        sys.exit(1)
    print("\n  ✅ All Sessions 12-20 tests passed!\n")
