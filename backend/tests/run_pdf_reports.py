"""
Aarama E-Invoicing — PDF Report Generation Tests (Session 15)
Comprehensive test coverage for:
  - PDF generator functions (all 4 report types)
  - PDF structural validation (header, pages, size)
  - Edge cases (empty data, single invoice, large batches)
  - Auto-dispatch via generate_pdf()
  - CSV backward compatibility

Run:  python tests/test_pdf_reports.py
"""
import sys, os

# Direct-import pattern (matches existing standalone tests)
# Avoids SQLAlchemy dependency chain via app/__init__.py
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app", "services"))

from compliance_reports import (
    generate_invoice_register, generate_vat_return,
    generate_scorecard, generate_exception_aging,
    register_to_csv, vat_return_to_csv,
    FTAInvoiceRegister, VATReturnSummary,
    ComplianceScorecard, ExceptionAgingReport,
)
from pdf_report_generator import (
    register_to_pdf, vat_return_to_pdf,
    scorecard_to_pdf, aging_to_pdf,
    generate_pdf, _fmt_amount, _get_styles,
)

from datetime import date, datetime, timezone
from decimal import Decimal


# ═══════════════════════════════════════════════════════════
# TEST FIXTURES
# ═══════════════════════════════════════════════════════════

SAMPLE_INVOICES = [
    {
        "invoice_number": "INV-2025-001",
        "issue_date": "2025-01-15",
        "type_code": "380",
        "currency_code": "AED",
        "buyer_name": "Emirates Steel Industries",
        "buyer_vat_id": "100234567890003",
        "sum_line_net": "10000.00",
        "total_vat": "500.00",
        "total_incl_vat": "10500.00",
        "state": "SUBMITTED",
        "validation_status": "PASSED",
        "submission_status": "SUBMITTED",
        "lines": [
            {"line_net_amount": "10000.00", "vat_info": {"vat_category_code": "S", "vat_rate": "5"}},
        ],
    },
    {
        "invoice_number": "INV-2025-002",
        "issue_date": "2025-01-18",
        "type_code": "380",
        "currency_code": "AED",
        "buyer_name": "Dubai Chamber of Commerce",
        "buyer_vat_id": "100987654321003",
        "sum_line_net": "25000.00",
        "total_vat": "1250.00",
        "total_incl_vat": "26250.00",
        "state": "VALIDATED",
        "validation_status": "PASSED",
        "submission_status": "PENDING",
        "lines": [
            {"line_net_amount": "15000.00", "vat_info": {"vat_category_code": "S", "vat_rate": "5"}},
            {"line_net_amount": "10000.00", "vat_info": {"vat_category_code": "Z", "vat_rate": "0"}},
        ],
    },
    {
        "invoice_number": "CN-2025-001",
        "issue_date": "2025-01-20",
        "type_code": "381",
        "currency_code": "AED",
        "buyer_name": "Al Futtaim Group",
        "buyer_vat_id": "100111222333003",
        "sum_line_net": "2000.00",
        "total_vat": "100.00",
        "total_incl_vat": "2100.00",
        "state": "RECEIVED",
        "validation_status": "FAILED",
        "submission_status": "PENDING",
        "lines": [
            {"line_net_amount": "2000.00", "vat_info": {"vat_category_code": "S", "vat_rate": "5"}},
        ],
        "failures": [
            {"rule_id": "PINT-AE-R001", "message": "TRN format invalid"},
            {"rule_id": "PINT-S-R003", "message": "Total mismatch"},
        ],
    },
]

SAMPLE_EXCEPTIONS = [
    {"opened_at": "2025-01-10", "status": "OPEN", "invoice_number": "INV-001", "amount": "5000"},
    {"opened_at": "2025-01-15", "status": "OPEN", "invoice_number": "INV-002", "amount": "3000"},
    {"opened_at": "2024-12-20", "status": "OPEN", "invoice_number": "INV-003", "amount": "12000"},
    {"opened_at": "2024-11-01", "status": "OPEN", "invoice_number": "INV-004", "amount": "8000"},
    {"opened_at": "2024-12-28", "status": "IN_PROGRESS", "invoice_number": "INV-005", "amount": "1500"},
    {"opened_at": "2025-01-05", "status": "RESOLVED", "invoice_number": "INV-006", "amount": "900"},
]


# ═══════════════════════════════════════════════════════════
# TEST RUNNER
# ═══════════════════════════════════════════════════════════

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
# COMPLIANCE REPORTS (data layer sanity checks)
# ═══════════════════════════════════════════════════════════

def t01():
    reg = generate_invoice_register(SAMPLE_INVOICES, tenant_name="Test Corp", tenant_trn="100000000000003")
    assert reg.meta.total_records == 3
    assert reg.total_taxable == Decimal("37000.00")
    assert reg.total_vat == Decimal("1850.00")
    assert "Tax Invoice" in reg.count_by_type
    assert "Credit Note" in reg.count_by_type

def t02():
    vr = generate_vat_return(SAMPLE_INVOICES, tenant_name="Test Corp", input_vat=Decimal("200"))
    assert vr.total_output_vat > Decimal("0")
    assert vr.net_vat_due == vr.total_output_vat - Decimal("200")
    assert len(vr.boxes) >= 10

def t03():
    sc = generate_scorecard(SAMPLE_INVOICES, tenant_name="Test Corp", previous_pass_rate=50.0)
    assert sc.total_invoices == 3
    assert sc.passed == 2
    assert sc.failed == 1
    assert sc.compliance_level in ("GREEN", "YELLOW", "RED")

def t04():
    aging = generate_exception_aging(SAMPLE_EXCEPTIONS, reference_date=date(2025, 1, 25))
    assert aging.total_open == 5
    assert aging.oldest_exception_days > 0


# ═══════════════════════════════════════════════════════════
# PDF GENERATOR — CORE TESTS
# ═══════════════════════════════════════════════════════════

def t10():
    reg = generate_invoice_register(SAMPLE_INVOICES, tenant_name="Test Corp", tenant_trn="100000000000003")
    pdf = register_to_pdf(reg)
    assert isinstance(pdf, bytes)
    assert len(pdf) > 1000, f"PDF too small: {len(pdf)} bytes"
    assert pdf[:5] == b"%PDF-"

def t11():
    vr = generate_vat_return(SAMPLE_INVOICES, tenant_name="Test Corp", tenant_trn="100000000000003")
    pdf = vat_return_to_pdf(vr)
    assert isinstance(pdf, bytes)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 1000

def t12():
    sc = generate_scorecard(SAMPLE_INVOICES, tenant_name="Test Corp", previous_pass_rate=60.0)
    pdf = scorecard_to_pdf(sc)
    assert isinstance(pdf, bytes)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 1000

def t13():
    aging = generate_exception_aging(SAMPLE_EXCEPTIONS, reference_date=date(2025, 1, 25))
    pdf = aging_to_pdf(aging)
    assert isinstance(pdf, bytes)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 1000

def t14():
    reg = generate_invoice_register(SAMPLE_INVOICES)
    assert generate_pdf(reg)[:5] == b"%PDF-"
    vr = generate_vat_return(SAMPLE_INVOICES)
    assert generate_pdf(vr)[:5] == b"%PDF-"
    sc = generate_scorecard(SAMPLE_INVOICES)
    assert generate_pdf(sc)[:5] == b"%PDF-"
    aging = generate_exception_aging(SAMPLE_EXCEPTIONS, reference_date=date(2025, 1, 25))
    assert generate_pdf(aging)[:5] == b"%PDF-"

def t15():
    try:
        generate_pdf({"not": "a report"})
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "Unsupported report type" in str(e)

def t16():
    import tempfile
    reg = generate_invoice_register(SAMPLE_INVOICES, tenant_name="File Test")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        path = f.name
    pdf = register_to_pdf(reg, output_path=path)
    assert os.path.exists(path)
    with open(path, "rb") as f:
        file_bytes = f.read()
    assert file_bytes == pdf
    os.unlink(path)


# ═══════════════════════════════════════════════════════════
# EDGE CASES
# ═══════════════════════════════════════════════════════════

def t20():
    reg = generate_invoice_register([SAMPLE_INVOICES[0]])
    pdf = register_to_pdf(reg)
    assert pdf[:5] == b"%PDF-"

def t21():
    big_batch = SAMPLE_INVOICES * 34
    reg = generate_invoice_register(big_batch, tenant_name="Bulk Test")
    pdf = register_to_pdf(reg)
    assert pdf[:5] == b"%PDF-"
    assert reg.meta.total_records == 102

def t22():
    all_passed = [
        {**SAMPLE_INVOICES[0], "validation_status": "PASSED"},
        {**SAMPLE_INVOICES[1], "validation_status": "PASSED"},
    ]
    sc = generate_scorecard(all_passed)
    assert sc.compliance_level == "GREEN"
    assert sc.pass_rate == 100.0
    pdf = scorecard_to_pdf(sc)
    assert pdf[:5] == b"%PDF-"

def t23():
    all_failed = [
        {**SAMPLE_INVOICES[0], "validation_status": "FAILED", "failures": [{"rule_id": "R001"}]},
        {**SAMPLE_INVOICES[1], "validation_status": "FAILED", "failures": [{"rule_id": "R002"}]},
    ]
    sc = generate_scorecard(all_failed)
    assert sc.compliance_level == "RED"
    assert sc.pass_rate == 0.0
    pdf = scorecard_to_pdf(sc)
    assert pdf[:5] == b"%PDF-"

def t24():
    all_resolved = [{"opened_at": "2025-01-01", "status": "RESOLVED", "invoice_number": "X", "amount": "100"}]
    aging = generate_exception_aging(all_resolved, reference_date=date(2025, 1, 25))
    assert aging.total_open == 0
    pdf = aging_to_pdf(aging)
    assert pdf[:5] == b"%PDF-"

def t25():
    zero_only = [{
        "invoice_number": "Z-001", "type_code": "380",
        "lines": [{"line_net_amount": "50000.00", "vat_info": {"vat_category_code": "Z", "vat_rate": "0"}}],
    }]
    vr = generate_vat_return(zero_only)
    assert vr.total_output_vat == Decimal("0")
    pdf = vat_return_to_pdf(vr)
    assert pdf[:5] == b"%PDF-"

def t26():
    mixed = [
        {**SAMPLE_INVOICES[0], "type_code": "380"},
        {**SAMPLE_INVOICES[1], "type_code": "381"},
        {**SAMPLE_INVOICES[2], "type_code": "383"},
        {**SAMPLE_INVOICES[0], "type_code": "389"},
    ]
    reg = generate_invoice_register(mixed, tenant_name="Mixed Types")
    assert len(reg.count_by_type) == 4
    pdf = register_to_pdf(reg)
    assert pdf[:5] == b"%PDF-"

def t27():
    vr = generate_vat_return(SAMPLE_INVOICES, input_vat=Decimal("999999"))
    assert vr.net_vat_due < 0
    pdf = vat_return_to_pdf(vr)
    assert pdf[:5] == b"%PDF-"

def t28():
    sc = generate_scorecard([{**SAMPLE_INVOICES[0], "validation_status": "PASSED"}])
    assert sc.estimated_penalty == Decimal("0")
    pdf = scorecard_to_pdf(sc)
    assert pdf[:5] == b"%PDF-"

def t29():
    reg = generate_invoice_register([])
    assert reg.meta.total_records == 0
    pdf = register_to_pdf(reg)
    assert pdf[:5] == b"%PDF-"


# ═══════════════════════════════════════════════════════════
# PDF CONTENT VALIDATION (pypdf)
# ═══════════════════════════════════════════════════════════

def t30():
    try:
        from pypdf import PdfReader
    except ImportError:
        return
    from io import BytesIO
    reg = generate_invoice_register(SAMPLE_INVOICES, tenant_name="Page Count Test")
    pdf = register_to_pdf(reg)
    reader = PdfReader(BytesIO(pdf))
    assert len(reader.pages) >= 1

def t31():
    try:
        from pypdf import PdfReader
    except ImportError:
        return
    from io import BytesIO
    sc = generate_scorecard(SAMPLE_INVOICES)
    pdf = scorecard_to_pdf(sc)
    reader = PdfReader(BytesIO(pdf))
    meta = reader.metadata
    assert meta and "Aarama" in (meta.author or "")

def t32():
    try:
        from pypdf import PdfReader
    except ImportError:
        return
    from io import BytesIO
    big = SAMPLE_INVOICES * 50
    reg = generate_invoice_register(big)
    pdf = register_to_pdf(reg)
    reader = PdfReader(BytesIO(pdf))
    assert len(reader.pages) >= 2, f"Expected multi-page, got {len(reader.pages)}"

def t33():
    try:
        from pypdf import PdfReader
    except ImportError:
        return
    from io import BytesIO
    for name, gen_fn, pdf_fn, args in [
        ("register", generate_invoice_register, register_to_pdf, (SAMPLE_INVOICES,)),
        ("vat_return", generate_vat_return, vat_return_to_pdf, (SAMPLE_INVOICES,)),
        ("scorecard", generate_scorecard, scorecard_to_pdf, (SAMPLE_INVOICES,)),
    ]:
        report = gen_fn(*args)
        pdf = pdf_fn(report)
        reader = PdfReader(BytesIO(pdf))
        text = reader.pages[0].extract_text()
        assert "AARAMA" in text.upper(), f"{name} PDF missing branding"


# ═══════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════

def t40():
    assert _fmt_amount(Decimal("1234.56")) == "1,234.56"
    assert _fmt_amount(Decimal("0")) == "0.00"
    assert _fmt_amount(Decimal("999999.99")) == "999,999.99"
    assert _fmt_amount("5000") == "5,000.00"

def t41():
    styles = _get_styles()
    required = ["title", "subtitle", "heading", "normal", "small",
                "cell", "cell_right", "cell_bold", "cell_header",
                "footer", "kpi_value", "kpi_label"]
    for key in required:
        assert key in styles, f"Missing style: {key}"

def t42():
    assert _fmt_amount("not-a-number") == "not-a-number"
    assert _fmt_amount(None) == "None"


# ═══════════════════════════════════════════════════════════
# CSV BACKWARD COMPATIBILITY
# ═══════════════════════════════════════════════════════════

def t50():
    reg = generate_invoice_register(SAMPLE_INVOICES, tenant_name="CSV Test", tenant_trn="100000000000003")
    csv_text = register_to_csv(reg)
    assert "FTA Invoice Register" in csv_text
    assert "INV-2025-001" in csv_text

def t51():
    vr = generate_vat_return(SAMPLE_INVOICES)
    csv_text = vat_return_to_csv(vr)
    assert "VAT Return" in csv_text


# ═══════════════════════════════════════════════════════════
# PDF SIZE SANITY
# ═══════════════════════════════════════════════════════════

def t55():
    reg = generate_invoice_register(SAMPLE_INVOICES)
    pdf = register_to_pdf(reg)
    assert len(pdf) < 500_000, f"Register PDF too large: {len(pdf)} bytes"
    sc = generate_scorecard(SAMPLE_INVOICES)
    pdf = scorecard_to_pdf(sc)
    assert len(pdf) < 500_000, f"Scorecard PDF too large: {len(pdf)} bytes"

def t56():
    big = SAMPLE_INVOICES * 100
    reg = generate_invoice_register(big)
    pdf = register_to_pdf(reg)
    assert len(pdf) < 2_000_000, f"Large PDF too big: {len(pdf)} bytes"


# ═══════════════════════════════════════════════════════════
# ROUND-TRIP CONSISTENCY
# ═══════════════════════════════════════════════════════════

def t60():
    reg = generate_invoice_register(SAMPLE_INVOICES, tenant_name="Deterministic Test")
    pdf1 = register_to_pdf(reg)
    pdf2 = register_to_pdf(reg)
    assert len(pdf1) == len(pdf2), f"Non-deterministic: {len(pdf1)} vs {len(pdf2)}"

def t61():
    reg_pdf = register_to_pdf(generate_invoice_register(SAMPLE_INVOICES))
    vr_pdf = vat_return_to_pdf(generate_vat_return(SAMPLE_INVOICES))
    sc_pdf = scorecard_to_pdf(generate_scorecard(SAMPLE_INVOICES))
    aging_pdf = aging_to_pdf(generate_exception_aging(SAMPLE_EXCEPTIONS, reference_date=date(2025, 1, 25)))
    sizes = {len(reg_pdf), len(vr_pdf), len(sc_pdf), len(aging_pdf)}
    assert len(sizes) == 4, f"Some PDFs same size: {[len(p) for p in [reg_pdf, vr_pdf, sc_pdf, aging_pdf]]}"


# ═══════════════════════════════════════════════════════════
# RUN ALL
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n╔══════════════════════════════════════════════════╗")
    print("║  Session 15 — PDF Report Generation Tests       ║")
    print("╚══════════════════════════════════════════════════╝\n")

    print("── Compliance Reports (data layer) ──")
    run_test("invoice register generation", t01)
    run_test("VAT return generation", t02)
    run_test("scorecard generation", t03)
    run_test("exception aging generation", t04)

    print("\n── PDF Generator (core) ──")
    run_test("register → PDF valid bytes", t10)
    run_test("VAT return → PDF valid bytes", t11)
    run_test("scorecard → PDF valid bytes", t12)
    run_test("aging → PDF valid bytes", t13)
    run_test("generate_pdf auto-dispatch", t14)
    run_test("generate_pdf rejects unknown type", t15)
    run_test("register → PDF writes to file", t16)

    print("\n── Edge Cases ──")
    run_test("single invoice PDF", t20)
    run_test("large batch (100+) PDF", t21)
    run_test("100% pass rate → GREEN", t22)
    run_test("0% pass rate → RED", t23)
    run_test("all resolved → 0 open", t24)
    run_test("zero-rated only → no output VAT", t25)
    run_test("mixed document types", t26)
    run_test("negative net VAT (reclaimable)", t27)
    run_test("no failures → zero penalty", t28)
    run_test("empty register still valid PDF", t29)

    print("\n── PDF Content Validation ──")
    run_test("PDF has ≥1 page", t30)
    run_test("PDF metadata has Aarama author", t31)
    run_test("large register → multi-page PDF", t32)
    run_test("all PDFs contain branding text", t33)

    print("\n── Helper Functions ──")
    run_test("_fmt_amount formatting", t40)
    run_test("_get_styles all required keys", t41)
    run_test("_fmt_amount bad input", t42)

    print("\n── CSV Backward Compat ──")
    run_test("register CSV still works", t50)
    run_test("VAT return CSV still works", t51)

    print("\n── PDF Size Sanity ──")
    run_test("PDFs under 500KB", t55)
    run_test("large batch under 2MB", t56)

    print("\n── Round-trip Consistency ──")
    run_test("deterministic PDF size", t60)
    run_test("all 4 types produce distinct PDFs", t61)

    print(f"\n{'='*50}")
    print(f"  TOTAL: {passed + failed}  |  PASSED: {passed}  |  FAILED: {failed}")
    print(f"{'='*50}")

    if failed > 0:
        sys.exit(1)
    print("\n  ✅ All Session 15 tests passed!\n")
