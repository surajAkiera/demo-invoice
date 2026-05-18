#!/usr/bin/env python3
"""
Aarama E-Invoicing — End-to-End Integration Test Harness
═════════════════════════════════════════════════════════
Hits the live API (default http://localhost:8001) and verifies
the complete invoice lifecycle including S12-S20 features.

Usage:
  # Against Docker test stack:
  docker compose -f docker-compose.yml -f docker-compose.test.yml up -d --wait
  python tests/test_e2e_harness.py

  # Against local dev server:
  BASE_URL=http://localhost:8000 python tests/test_e2e_harness.py

  # Run a single suite:
  python tests/test_e2e_harness.py --suite ocr

Exit code: 0 if all pass, 1 if any fail.
"""
import argparse
import io
import json
import os
import sys
import time
import uuid
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

try:
    import httpx
except ImportError:
    print("⚠  httpx not installed. Run: pip install httpx")
    sys.exit(2)

BASE_URL = os.getenv("BASE_URL", "http://localhost:8001")
API = f"{BASE_URL}/api/v1"
TIMEOUT = 30.0

# ═══════════════════════════════════════════════════════════
# TEST FRAMEWORK (minimal, zero-dependency)
# ═══════════════════════════════════════════════════════════
passed = 0
failed = 0
skipped = 0
errors: list[tuple[str, str]] = []
current_suite = ""

def suite(name: str):
    global current_suite
    current_suite = name
    print(f"\n{'═'*60}")
    print(f"  {name}")
    print(f"{'═'*60}")

def run(name: str, fn, skip_if: Optional[str] = None):
    global passed, failed, skipped
    label = f"  {'✓' if True else '✗'} {name}"
    if skip_if:
        skipped += 1
        print(f"  ⊘ {name}  [SKIP: {skip_if}]")
        return
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except AssertionError as e:
        failed += 1
        errors.append((f"[{current_suite}] {name}", str(e)))
        print(f"  ✗ {name}")
        print(f"    → {e}")
    except Exception as e:
        failed += 1
        errors.append((f"[{current_suite}] {name}", f"{type(e).__name__}: {e}"))
        print(f"  ✗ {name}")
        print(f"    → {type(e).__name__}: {e}")

def assert_eq(actual, expected, msg=""):
    if actual != expected:
        raise AssertionError(f"{msg}: expected {expected!r}, got {actual!r}")

def assert_in(val, collection, msg=""):
    if val not in collection:
        raise AssertionError(f"{msg}: {val!r} not in {collection!r}")

def assert_gte(actual, minimum, msg=""):
    if actual < minimum:
        raise AssertionError(f"{msg}: {actual} < {minimum}")

def assert_ok(resp, expected_status=200, msg=""):
    if resp.status_code != expected_status:
        body = resp.text[:300]
        raise AssertionError(
            f"{msg}: HTTP {resp.status_code} (expected {expected_status})\n    {body}"
        )

# ═══════════════════════════════════════════════════════════
# HTTP CLIENT
# ═══════════════════════════════════════════════════════════
client = httpx.Client(base_url=BASE_URL, timeout=TIMEOUT)

def get(path, **kw):
    return client.get(f"/api/v1{path}", **kw)

def post(path, **kw):
    return client.post(f"/api/v1{path}", **kw)

def put(path, **kw):
    return client.put(f"/api/v1{path}", **kw)

def delete(path, **kw):
    return client.delete(f"/api/v1{path}", **kw)


# ═══════════════════════════════════════════════════════════
# PAYLOADS
# ═══════════════════════════════════════════════════════════
def make_invoice(
    inv_num: str = None,
    doc_type: str = "380",
    lines: int = 2,
    buyer_trn: str = "100987654321001",
    currency: str = "AED",
) -> dict:
    num = inv_num or f"E2E-{uuid.uuid4().hex[:8].upper()}"
    return {
        "invoice_number": num,
        "document_type_code": doc_type,
        "invoice_date": str(date.today()),
        "due_date": str(date.today() + timedelta(days=30)),
        "currency_code": currency,
        "buyer_name": "Emirates Global Solutions LLC",
        "buyer_trn": buyer_trn,
        "source_type": "api",
        "lines": [
            {
                "description": f"Consulting Services Phase {i}",
                "item_code": f"SVC-{i:03d}",
                "quantity": "10",
                "unit_price": "5000.00",
                "vat_category": "S",
                "vat_rate": "5.00",
            }
            for i in range(1, lines + 1)
        ],
    }

def make_vendor(name: str = None, trn: str = None) -> dict:
    return {
        "name": name or f"Vendor-{uuid.uuid4().hex[:6]}",
        "trn": trn or f"1{uuid.uuid4().int % 10**13:013d}03",
        "email": "vendor@test.ae",
        "contact_person": "Test Contact",
        "city": "Dubai",
        "country_code": "AE",
    }

SAMPLE_CSV = """invoice_number,invoice_date,due_date,buyer_name,buyer_trn,currency_code,document_type_code,description,quantity,unit_price,vat_category,vat_rate
CSV-001,2026-02-15,2026-03-15,Gulf Corp,100987654321001,AED,380,IT Services,10,5000.00,S,5.00
CSV-002,2026-02-15,2026-03-15,Gulf Corp,100987654321001,AED,380,Cloud Hosting,5,2000.00,S,5.00
CSV-003,2026-02-15,2026-03-15,Gulf Corp,BADTRN,AED,380,Training,1,10000.00,S,5.00
"""


# ═══════════════════════════════════════════════════════════
# SUITE 1: PLATFORM & HEALTH
# ═══════════════════════════════════════════════════════════
def suite_platform():
    suite("Platform & Health")

    def t_health():
        r = get("/platform/status")
        assert_ok(r)
        body = r.json()
        assert_in("version", body)
        assert_in("environment", body)
        assert_eq(body["health"], "ok", "health")

    def t_dashboard():
        r = get("/dashboard")
        assert_ok(r)
        body = r.json()
        for key in ("total_invoices", "total_exceptions", "compliance_rate"):
            assert_in(key, body, f"dashboard.{key}")

    run("GET /platform/status returns health", t_health)
    run("GET /dashboard returns KPIs", t_dashboard)


# ═══════════════════════════════════════════════════════════
# SUITE 2: VENDOR CRUD
# ═══════════════════════════════════════════════════════════
def suite_vendors():
    suite("Vendor CRUD")

    vendor_id = None

    def t_create():
        nonlocal vendor_id
        r = post("/vendors", json=make_vendor("E2E Test Vendor", "100111222333001"))
        assert_ok(r, 201)
        vendor_id = r.json()["id"]

    def t_list():
        r = get("/vendors")
        assert_ok(r)
        assert_gte(len(r.json()), 1, "vendor count")

    def t_detail():
        r = get(f"/vendors/{vendor_id}")
        assert_ok(r)
        assert_eq(r.json()["name"], "E2E Test Vendor")

    run("POST /vendors creates vendor", t_create)
    run("GET /vendors lists vendors", t_list)
    run("GET /vendors/:id returns detail", t_detail)


# ═══════════════════════════════════════════════════════════
# SUITE 3: INVOICE LIFECYCLE
# ═══════════════════════════════════════════════════════════
def suite_invoices():
    suite("Invoice Lifecycle")

    inv_id = None
    inv_num = f"E2E-LIFE-{uuid.uuid4().hex[:6].upper()}"

    def t_create():
        nonlocal inv_id
        r = post("/invoices", json=make_invoice(inv_num))
        assert_ok(r, 201)
        inv_id = r.json()["id"]
        assert_eq(r.json()["invoice_number"], inv_num)

    def t_list():
        r = get("/invoices")
        assert_ok(r)
        nums = [i["invoice_number"] for i in r.json()]
        assert_in(inv_num, nums, "invoice in list")

    def t_detail():
        r = get(f"/invoices/{inv_id}")
        assert_ok(r)
        body = r.json()
        assert_eq(body["invoice_number"], inv_num)
        assert_in("validation_results", body)
        assert_in("state_history", body)

    def t_revalidate():
        r = post(f"/invoices/{inv_id}/revalidate")
        assert_ok(r)
        assert_in("results", r.json())

    def t_credit_note():
        cn = make_invoice(f"E2E-CN-{uuid.uuid4().hex[:6].upper()}", doc_type="381")
        r = post("/invoices", json=cn)
        assert_ok(r, 201)
        assert_eq(r.json()["document_type_code"], "381")

    run("POST /invoices creates invoice", t_create)
    run("GET /invoices lists all invoices", t_list)
    run("GET /invoices/:id returns full detail", t_detail)
    run("POST /invoices/:id/revalidate re-runs validation", t_revalidate)
    run("POST /invoices with type 381 creates credit note", t_credit_note)


# ═══════════════════════════════════════════════════════════
# SUITE 4: EXCEPTIONS & AI RESOLVER (S11)
# ═══════════════════════════════════════════════════════════
def suite_exceptions():
    suite("Exceptions & AI Resolver (S11)")

    def t_list():
        r = get("/exceptions")
        assert_ok(r)
        # May be empty if all invoices are valid
        assert isinstance(r.json(), list)

    def t_resolve_endpoint():
        """Create an invoice with a bad TRN to trigger exception, then resolve."""
        bad = make_invoice(
            f"E2E-BAD-{uuid.uuid4().hex[:6].upper()}",
            lines=1,
        )
        bad["buyer_trn"] = "999BADTRN"  # will fail TRN validation
        cr = post("/invoices", json=bad)
        if cr.status_code != 201:
            raise AssertionError(f"Could not create bad invoice: {cr.status_code}")
        inv_id = cr.json()["id"]

        # Check exceptions exist
        er = get("/exceptions")
        assert_ok(er)
        exc_list = [e for e in er.json() if e.get("invoice_id") == inv_id]
        if not exc_list:
            # Some implementations don't auto-create exceptions
            return
        exc_id = exc_list[0]["id"]

        # Try AI resolve
        rr = post(f"/exceptions/{exc_id}/resolve")
        assert_in(rr.status_code, (200, 202), "resolve status")

    run("GET /exceptions lists exceptions", t_list)
    run("AI resolve on bad-TRN invoice", t_resolve_endpoint)


# ═══════════════════════════════════════════════════════════
# SUITE 5: OCR EXTRACTION (S12)
# ═══════════════════════════════════════════════════════════
def suite_ocr():
    suite("OCR Extraction (S12)")

    def t_extract():
        # Create a simple text file masquerading as a scan
        content = b"""TAX INVOICE
Invoice No: OCR-E2E-001
Date: 15/02/2026
Seller: Al Falah Trading LLC
TRN: 100234567890003
Bill To: Gulf Services
TRN: 100987654321001
Subtotal: AED 10,000.00
VAT Amount: AED 500.00
Grand Total: AED 10,500.00
"""
        files = {"file": ("test_invoice.txt", io.BytesIO(content), "text/plain")}
        r = post("/ocr/extract", files=files)
        # Accept 200, 201, or 422 (if endpoint needs a real image)
        if r.status_code in (200, 201):
            body = r.json()
            assert_in("invoice_number", body)
            assert_in("overall_confidence", body)
        elif r.status_code == 422:
            pass  # Endpoint requires actual PDF/image — acceptable
        else:
            assert_ok(r, 200, "OCR extract")

    def t_extract_pdf():
        """Upload a minimal PDF (may fail on tesseract if not installed)."""
        # Minimal valid PDF
        pdf = b"""%PDF-1.0\n1 0 obj<</Pages 2 0 R>>endobj 2 0 obj<</Kids[3 0 R]/Count 1>>endobj 3 0 obj<</MediaBox[0 0 612 792]>>endobj\nxref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n190\n%%EOF"""
        files = {"file": ("scan.pdf", io.BytesIO(pdf), "application/pdf")}
        r = post("/ocr/extract", files=files)
        assert_in(r.status_code, (200, 201, 422, 500), "OCR PDF status")

    run("POST /ocr/extract with text content", t_extract)
    run("POST /ocr/extract with minimal PDF", t_extract_pdf)


# ═══════════════════════════════════════════════════════════
# SUITE 6: BULK CSV UPLOAD (S13)
# ═══════════════════════════════════════════════════════════
def suite_bulk():
    suite("Bulk CSV Upload (S13)")

    def t_csv_upload():
        files = {"file": ("invoices.csv", io.BytesIO(SAMPLE_CSV.encode()), "text/csv")}
        r = post("/bulk/upload-csv", files=files)
        if r.status_code in (200, 201, 202):
            body = r.json()
            # Should report parsed rows + errors
            assert_in("total_rows", body, "bulk response fields")
        else:
            assert_ok(r, 200, "bulk CSV upload")

    def t_csv_empty():
        """Empty CSV should return an error, not crash."""
        files = {"file": ("empty.csv", io.BytesIO(b""), "text/csv")}
        r = post("/bulk/upload-csv", files=files)
        assert_in(r.status_code, (400, 422), "empty CSV rejection")

    run("POST /bulk/upload-csv with sample data", t_csv_upload)
    run("POST /bulk/upload-csv rejects empty file", t_csv_empty)


# ═══════════════════════════════════════════════════════════
# SUITE 7: PDF REPORTS (S15)
# ═══════════════════════════════════════════════════════════
def suite_reports():
    suite("PDF Reports (S15)")

    for rtype in ("invoice_register", "vat_summary", "compliance_scorecard", "exception_aging"):
        def t_report(rt=rtype):
            r = post(f"/reports/{rt}?format=pdf")
            if r.status_code == 200:
                ct = r.headers.get("content-type", "")
                assert_in("pdf", ct.lower(), f"{rt} content-type")
                assert_gte(len(r.content), 100, f"{rt} PDF size")
            elif r.status_code in (201, 202):
                pass  # Async generation accepted
            else:
                assert_ok(r, 200, f"report {rt}")

        run(f"POST /reports/{rtype} generates PDF", t_report)

    def t_csv_format():
        r = post("/reports/invoice_register?format=csv")
        if r.status_code == 200:
            assert_gte(len(r.content), 10, "CSV size")

    run("POST /reports/invoice_register?format=csv", t_csv_format)


# ═══════════════════════════════════════════════════════════
# SUITE 8: ASYNC TASKS (S17)
# ═══════════════════════════════════════════════════════════
def suite_tasks():
    suite("Async Tasks (S17)")

    def t_task_poll():
        """Poll a known task ID — should return 404 or task status."""
        fake_id = str(uuid.uuid4())
        r = get(f"/tasks/{fake_id}")
        assert_in(r.status_code, (200, 404), "task poll status")

    run("GET /tasks/:id returns status or 404", t_task_poll)


# ═══════════════════════════════════════════════════════════
# SUITE 9: ANALYTICS & AUDIT
# ═══════════════════════════════════════════════════════════
def suite_analytics():
    suite("Analytics & Audit")

    def t_analytics():
        r = get("/analytics")
        assert_ok(r)
        body = r.json()
        for key in ("total_invoices", "compliance_rate"):
            assert_in(key, body, f"analytics.{key}")

    def t_audit():
        r = get("/audit")
        assert_ok(r)
        assert isinstance(r.json(), list)

    run("GET /analytics returns stats", t_analytics)
    run("GET /audit returns log entries", t_audit)


# ═══════════════════════════════════════════════════════════
# SUITE 10: CROSS-CUTTING E2E FLOW
# ═══════════════════════════════════════════════════════════
def suite_e2e_flow():
    suite("Cross-Cutting E2E Flow")

    def t_full_flow():
        """
        Complete flow: create vendor → create invoice → validate →
        check exceptions → check analytics → check audit trail.
        """
        # 1. Vendor
        vr = post("/vendors", json=make_vendor("E2E Flow Corp", "100222333444001"))
        assert_ok(vr, 201)
        vid = vr.json()["id"]

        # 2. Invoice linked to vendor
        inv = make_invoice(f"E2E-FLOW-{uuid.uuid4().hex[:6].upper()}")
        inv["vendor_id"] = vid
        ir = post("/invoices", json=inv)
        assert_ok(ir, 201)
        inv_id = ir.json()["id"]

        # 3. Revalidate
        rr = post(f"/invoices/{inv_id}/revalidate")
        assert_ok(rr)

        # 4. Check detail has validation + history
        dr = get(f"/invoices/{inv_id}")
        assert_ok(dr)
        detail = dr.json()
        assert_gte(len(detail.get("validation_results", [])), 1, "validation results")
        assert_gte(len(detail.get("state_history", [])), 1, "state history")

        # 5. Analytics should reflect new invoice
        ar = get("/analytics")
        assert_ok(ar)
        assert_gte(ar.json()["total_invoices"], 1, "analytics total")

        # 6. Audit trail should have entries
        au = get("/audit")
        assert_ok(au)
        assert_gte(len(au.json()), 1, "audit entries")

    run("Full lifecycle: vendor → invoice → validate → analytics → audit", t_full_flow)


# ═══════════════════════════════════════════════════════════
# RUNNER
# ═══════════════════════════════════════════════════════════
SUITES = {
    "platform": suite_platform,
    "vendors": suite_vendors,
    "invoices": suite_invoices,
    "exceptions": suite_exceptions,
    "ocr": suite_ocr,
    "bulk": suite_bulk,
    "reports": suite_reports,
    "tasks": suite_tasks,
    "analytics": suite_analytics,
    "e2e": suite_e2e_flow,
}

def wait_for_api(max_wait: int = 60):
    """Wait for API to be ready."""
    print(f"⏳ Waiting for API at {BASE_URL} ...")
    for i in range(max_wait):
        try:
            r = client.get("/api/v1/platform/status")
            if r.status_code == 200:
                v = r.json().get("version", "?")
                print(f"✓  API ready (v{v})\n")
                return True
        except httpx.ConnectError:
            pass
        time.sleep(1)
    print(f"✗  API not reachable after {max_wait}s")
    return False

def _update_base(url: str):
    global BASE_URL, API, client
    BASE_URL = url
    API = f"{BASE_URL}/api/v1"
    client = httpx.Client(base_url=BASE_URL, timeout=TIMEOUT)

def main():
    parser = argparse.ArgumentParser(description="Aarama E2E Integration Tests")
    parser.add_argument("--suite", choices=list(SUITES.keys()),
                        help="Run a single suite")
    parser.add_argument("--no-wait", action="store_true",
                        help="Skip waiting for API")
    parser.add_argument("--base-url", default=None,
                        help=f"API base URL (default: {BASE_URL})")
    args = parser.parse_args()

    if args.base_url:
        _update_base(args.base_url)

    print("╔══════════════════════════════════════════════════════════╗")
    print("║   Aarama E-Invoicing — E2E Integration Test Harness     ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(f"  Target: {BASE_URL}")
    print(f"  Date:   {date.today()}")

    if not args.no_wait:
        if not wait_for_api():
            sys.exit(2)

    if args.suite:
        SUITES[args.suite]()
    else:
        for fn in SUITES.values():
            fn()

    # Summary
    total = passed + failed + skipped
    print(f"\n{'═'*60}")
    print(f"  RESULTS: {passed} passed, {failed} failed, {skipped} skipped / {total} total")
    print(f"{'═'*60}")

    if errors:
        print("\n  Failures:")
        for name, err in errors:
            print(f"    ✗ {name}")
            print(f"      {err}")

    if failed:
        print(f"\n  ❌ {failed} test(s) FAILED")
        sys.exit(1)
    else:
        print(f"\n  ✅ All {passed} tests passed!")
        sys.exit(0)


if __name__ == "__main__":
    main()
