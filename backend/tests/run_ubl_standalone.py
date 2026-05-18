"""
UBL 2.1 Generator — Test Suite
52 tests covering:
  - XML structure & required elements
  - Document types (380, 381, 383)
  - Seller/Buyer party mapping
  - Tax total breakdown
  - Line items with discounts
  - Multi-currency support
  - Hash generation
  - Edge cases
"""
import sys, uuid, hashlib
from datetime import date
from decimal import Decimal

from ubl_generator import (
    generate_ubl, generate_xml_hash, validate_ubl_structure,
    UBLInvoiceData, UBLLineData, PartyData, UBLBuilder,
    CUSTOMIZATION_ID, PROFILE_ID, UBL_NS, CN_NS, PEPPOL_SCHEME_AE,
)

passed = 0
failed = 0
errors = []

def run_test(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        errors.append((name, str(e)))
        print(f"  ✗ {name}: {e}")

def make_seller():
    return PartyData(
        name="Aarama Ventures LLP", trade_name="Aarama",
        trn="100234567890003", email="billing@aarama.ai",
        phone="+971-4-1234567", address_line1="DMCC, Almas Tower",
        city="Dubai", emirate="Dubai", country_code="AE",
        postal_code="00000",
    )

def make_buyer():
    return PartyData(
        name="Gulf Petroleum Services", trn="100345678901234",
        email="ap@gulfpetro.ae", address_line1="Al Reem Island",
        city="Abu Dhabi", country_code="AE",
    )

def make_line(**kw):
    d = dict(line_number=1, description="Server Hardware", item_code="8471",
        unit_code="EA", quantity=Decimal("2"), unit_price=Decimal("5000.00"),
        line_total=Decimal("10000.00"), vat_category="S",
        vat_rate=Decimal("5.00"), vat_amount=Decimal("500.00"))
    d.update(kw)
    return UBLLineData(**d)

def make_data(**kw):
    d = dict(
        invoice_uuid=str(uuid.uuid4()),
        invoice_number="INV-2026-0001",
        document_type_code="380",
        invoice_date=date(2026, 2, 15),
        due_date=date(2026, 3, 15),
        currency_code="AED",
        seller=make_seller(), buyer=make_buyer(),
        subtotal=Decimal("10000.00"),
        total_vat=Decimal("500.00"),
        total_amount=Decimal("10500.00"),
        lines=[make_line()],
    )
    d.update(kw)
    return UBLInvoiceData(**d)

def gen(**kw):
    """Generate XML from test data."""
    return generate_ubl(make_data(**kw))


# ============================================================
# 1. XML STRUCTURE (12 tests)
# ============================================================
print("=== XML STRUCTURE (12 tests) ===")

def t1():
    xml = gen()
    if not xml.startswith('<?xml version="1.0"'):
        raise Exception("Missing XML declaration")
run_test("XML declaration", t1)

def t2():
    xml = gen()
    if UBL_NS not in xml:
        raise Exception("Missing UBL namespace")
run_test("UBL namespace", t2)

def t3():
    xml = gen()
    if "xmlns:cac" not in xml or "xmlns:cbc" not in xml:
        raise Exception("Missing CAC/CBC namespaces")
run_test("CAC/CBC namespaces", t3)

def t4():
    xml = gen()
    if CUSTOMIZATION_ID not in xml:
        raise Exception("Missing CustomizationID")
run_test("CustomizationID", t4)

def t5():
    xml = gen()
    if PROFILE_ID not in xml:
        raise Exception("Missing ProfileID")
run_test("ProfileID", t5)

def t6():
    xml = gen()
    if "<cbc:ID>INV-2026-0001</cbc:ID>" not in xml:
        raise Exception("Missing invoice number")
run_test("invoice number in ID", t6)

def t7():
    xml = gen()
    if "<cbc:IssueDate>2026-02-15</cbc:IssueDate>" not in xml:
        raise Exception("Missing issue date")
run_test("issue date", t7)

def t8():
    xml = gen()
    if "<cbc:DueDate>2026-03-15</cbc:DueDate>" not in xml:
        raise Exception("Missing due date")
run_test("due date", t8)

def t9():
    xml = gen()
    if "<cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>" not in xml:
        raise Exception("Missing type code")
run_test("invoice type code 380", t9)

def t10():
    xml = gen()
    if "<cbc:DocumentCurrencyCode>AED</cbc:DocumentCurrencyCode>" not in xml:
        raise Exception("Missing currency")
run_test("currency code", t10)

def t11():
    xml = gen()
    if "<cbc:PaymentMeansCode>30</cbc:PaymentMeansCode>" not in xml:
        raise Exception("Missing payment means")
run_test("payment means", t11)

def t12():
    xml = gen()
    errs = validate_ubl_structure(xml)
    if errs:
        raise Exception(f"Structural errors: {errs}")
run_test("structural validation passes", t12)


# ============================================================
# 2. DOCUMENT TYPES (4 tests)
# ============================================================
print("\n=== DOCUMENT TYPES (4 tests) ===")

def t13():
    xml = gen(document_type_code="380")
    if "<Invoice" not in xml or "</Invoice>" not in xml:
        raise Exception("Not an Invoice root")
    if "CreditNote" in xml:
        raise Exception("Should not be CreditNote")
run_test("380 = Invoice root", t13)

def t14():
    xml = gen(document_type_code="381")
    if "<CreditNote" not in xml or "</CreditNote>" not in xml:
        raise Exception("Not a CreditNote root")
    if "<cbc:CreditNoteTypeCode>381</cbc:CreditNoteTypeCode>" not in xml:
        raise Exception("Missing CreditNoteTypeCode")
run_test("381 = CreditNote root", t14)

def t15():
    xml = gen(document_type_code="381")
    if "cac:CreditNoteLine" not in xml:
        raise Exception("Should use CreditNoteLine")
    if "CreditedQuantity" not in xml:
        raise Exception("Should use CreditedQuantity")
run_test("381 uses CreditNoteLine", t15)

def t16():
    xml = gen(document_type_code="383")
    if "<cbc:InvoiceTypeCode>383</cbc:InvoiceTypeCode>" not in xml:
        raise Exception("Missing debit note type code")
run_test("383 = Debit Note type code", t16)


# ============================================================
# 3. PARTY MAPPING (10 tests)
# ============================================================
print("\n=== PARTY MAPPING (10 tests) ===")

def t17():
    xml = gen()
    if "cac:AccountingSupplierParty" not in xml:
        raise Exception("Missing supplier party")
run_test("supplier party present", t17)

def t18():
    xml = gen()
    if "cac:AccountingCustomerParty" not in xml:
        raise Exception("Missing customer party")
run_test("customer party present", t18)

def t19():
    xml = gen()
    if ">Aarama<" not in xml:
        raise Exception("Missing seller trade name")
run_test("seller trade name", t19)

def t20():
    xml = gen()
    if ">100234567890003<" not in xml:
        raise Exception("Missing seller TRN")
run_test("seller TRN", t20)

def t21():
    xml = gen()
    if ">100345678901234<" not in xml:
        raise Exception("Missing buyer TRN")
run_test("buyer TRN", t21)

def t22():
    xml = gen()
    if f'schemeID="{PEPPOL_SCHEME_AE}"' not in xml:
        raise Exception("Missing Peppol scheme")
run_test("Peppol endpoint scheme", t22)

def t23():
    xml = gen()
    if ">billing@aarama.ai<" not in xml:
        raise Exception("Missing seller email")
run_test("seller email in Contact", t23)

def t24():
    xml = gen()
    if ">DMCC, Almas Tower<" not in xml:
        raise Exception("Missing seller address")
run_test("seller address", t24)

def t25():
    xml = gen()
    if ">Dubai<" not in xml:
        raise Exception("Missing city")
run_test("city name", t25)

def t26():
    xml = gen()
    if "<cbc:IdentificationCode>AE</cbc:IdentificationCode>" not in xml:
        raise Exception("Missing country code")
run_test("country code AE", t26)


# ============================================================
# 4. TAX TOTAL (6 tests)
# ============================================================
print("\n=== TAX TOTAL (6 tests) ===")

def t27():
    xml = gen()
    if "cac:TaxTotal" not in xml:
        raise Exception("Missing TaxTotal")
run_test("TaxTotal present", t27)

def t28():
    xml = gen()
    if 'currencyID="AED">500.00</cbc:TaxAmount>' not in xml:
        raise Exception("Wrong tax amount")
run_test("tax amount 500.00 AED", t28)

def t29():
    xml = gen()
    if "cac:TaxSubtotal" not in xml:
        raise Exception("Missing TaxSubtotal")
run_test("TaxSubtotal present", t29)

def t30():
    xml = gen()
    if ">5.00</cbc:Percent>" not in xml:
        raise Exception("Missing VAT percent")
run_test("VAT percent 5.00", t30)

def t31():
    xml = gen()
    count = xml.count("<cbc:ID>VAT</cbc:ID>")
    if count < 2:
        raise Exception(f"Expected VAT scheme in subtotal + line, got {count}")
run_test("VAT tax scheme ID", t31)

def t32():
    lines = [
        make_line(line_number=1, vat_category="S", vat_rate=Decimal("5"), vat_amount=Decimal("500")),
        make_line(line_number=2, vat_category="Z", vat_rate=Decimal("0"),
                  vat_amount=Decimal("0"), line_total=Decimal("2000")),
    ]
    data = make_data(subtotal=Decimal("12000"), total_vat=Decimal("500"),
                     total_amount=Decimal("12500"), lines=lines)
    xml = generate_ubl(data)
    count = xml.count("cac:TaxSubtotal")
    if count < 4:  # 2 open + 2 close
        raise Exception(f"Expected 2 TaxSubtotals for S+Z, got tags={count}")
run_test("multi-rate tax subtotals", t32)


# ============================================================
# 5. MONETARY TOTALS (5 tests)
# ============================================================
print("\n=== MONETARY TOTALS (5 tests) ===")

def t33():
    xml = gen()
    if "cac:LegalMonetaryTotal" not in xml:
        raise Exception("Missing LegalMonetaryTotal")
run_test("LegalMonetaryTotal present", t33)

def t34():
    xml = gen()
    if 'currencyID="AED">10000.00</cbc:LineExtensionAmount>' not in xml:
        raise Exception("Wrong subtotal")
run_test("LineExtensionAmount = subtotal", t34)

def t35():
    xml = gen()
    if 'currencyID="AED">10500.00</cbc:TaxInclusiveAmount>' not in xml:
        raise Exception("Wrong total")
run_test("TaxInclusiveAmount = total", t35)

def t36():
    xml = gen()
    if 'currencyID="AED">10500.00</cbc:PayableAmount>' not in xml:
        raise Exception("Wrong payable")
run_test("PayableAmount = total", t36)

def t37():
    data = make_data(prepaid_amount=Decimal("1000"))
    xml = generate_ubl(data)
    if "PrepaidAmount" not in xml:
        raise Exception("Missing PrepaidAmount")
    if 'currencyID="AED">9500.00</cbc:PayableAmount>' not in xml:
        raise Exception("PayableAmount should be total - prepaid")
run_test("prepaid reduces payable", t37)


# ============================================================
# 6. LINE ITEMS (8 tests)
# ============================================================
print("\n=== LINE ITEMS (8 tests) ===")

def t38():
    xml = gen()
    if "cac:InvoiceLine" not in xml:
        raise Exception("Missing InvoiceLine")
run_test("InvoiceLine present", t38)

def t39():
    xml = gen()
    if ">Server Hardware<" not in xml:
        raise Exception("Missing item description")
run_test("item description", t39)

def t40():
    xml = gen()
    if 'unitCode="EA"' not in xml:
        raise Exception("Missing unit code")
run_test("unit code EA", t40)

def t41():
    xml = gen()
    if 'listID="HSN"' not in xml:
        raise Exception("Missing HSN classification")
    if ">8471<" not in xml:
        raise Exception("Missing item code")
run_test("HSN item code 8471", t41)

def t42():
    xml = gen()
    if "cac:Price" not in xml:
        raise Exception("Missing Price element")
    if 'currencyID="AED">5000.00</cbc:PriceAmount>' not in xml:
        raise Exception("Wrong unit price")
run_test("unit price", t42)

def t43():
    line = make_line(discount_amount=Decimal("100"), discount_reason="Loyalty discount")
    data = make_data(lines=[line])
    xml = generate_ubl(data)
    if "cac:AllowanceCharge" not in xml:
        raise Exception("Missing AllowanceCharge")
    if ">Loyalty discount<" not in xml:
        raise Exception("Missing discount reason")
run_test("line discount", t43)

def t44():
    lines = [
        make_line(line_number=1, description="Item A"),
        make_line(line_number=2, description="Item B", item_code="8523"),
        make_line(line_number=3, description="Item C", item_code="4901"),
    ]
    data = make_data(lines=lines, subtotal=Decimal("30000"),
                     total_vat=Decimal("1500"), total_amount=Decimal("31500"))
    xml = generate_ubl(data)
    count = xml.count("<cbc:ID>") 
    # Should have line IDs 1, 2, 3 among others
    if ">1<" not in xml or ">2<" not in xml or ">3<" not in xml:
        raise Exception("Missing line numbers")
run_test("multi-line numbering", t44)

def t45():
    line = make_line(item_code=None)
    data = make_data(lines=[line])
    xml = generate_ubl(data)
    if "CommodityClassification" in xml:
        raise Exception("Should omit classification when no item code")
run_test("no HSN when item_code=None", t45)


# ============================================================
# 7. HASH & VALIDATION (4 tests)
# ============================================================
print("\n=== HASH & VALIDATION (4 tests) ===")

def t46():
    xml = gen()
    h = generate_xml_hash(xml)
    expected = hashlib.sha256(xml.encode("utf-8")).hexdigest()
    if h != expected:
        raise Exception(f"Hash mismatch")
    if len(h) != 64:
        raise Exception(f"Hash length {len(h)} != 64")
run_test("SHA-256 hash", t46)

def t47():
    xml = gen()
    h1 = generate_xml_hash(xml)
    h2 = generate_xml_hash(xml)
    if h1 != h2:
        raise Exception("Same XML should produce same hash")
run_test("hash deterministic", t47)

def t48():
    xml = gen()
    errs = validate_ubl_structure(xml)
    if errs:
        raise Exception(f"Errors: {errs}")
run_test("validate_ubl_structure passes", t48)

def t49():
    errs = validate_ubl_structure("<bad>xml</bad>")
    if len(errs) == 0:
        raise Exception("Should detect errors in bad XML")
run_test("validate catches bad XML", t49)


# ============================================================
# 8. EDGE CASES (3 tests)
# ============================================================
print("\n=== EDGE CASES (3 tests) ===")

def t50():
    """XML-escape special characters in names."""
    seller = make_seller()
    seller.name = 'Al Falah & Sons "Trading" <LLC>'
    data = make_data(seller=seller)
    xml = generate_ubl(data)
    if "&amp;" not in xml or "&lt;" not in xml or "&quot;" not in xml:
        raise Exception("Special chars not escaped")
    errs = validate_ubl_structure(xml)
    if errs:
        raise Exception(f"Structure errors: {errs}")
run_test("XML escape special chars", t50)

def t51():
    """Multi-currency with exchange rate."""
    data = make_data(currency_code="USD", exchange_rate=Decimal("3.6725"))
    xml = generate_ubl(data)
    if 'currencyID="USD"' not in xml:
        raise Exception("Missing USD currency")
    if "<cbc:TaxCurrencyCode>AED</cbc:TaxCurrencyCode>" not in xml:
        raise Exception("Missing tax currency AED")
run_test("USD with AED tax currency", t51)

def t52():
    """Large invoice — 50M AED."""
    line = make_line(quantity=Decimal("1"), unit_price=Decimal("50000000.00"),
                     line_total=Decimal("50000000.00"), vat_amount=Decimal("2500000.00"))
    data = make_data(subtotal=Decimal("50000000.00"), total_vat=Decimal("2500000.00"),
                     total_amount=Decimal("52500000.00"), lines=[line])
    xml = generate_ubl(data)
    if "50000000.00" not in xml:
        raise Exception("Large amount not in XML")
    errs = validate_ubl_structure(xml)
    if errs:
        raise Exception(f"Structure errors: {errs}")
run_test("50M AED invoice", t52)


# ============================================================
# SUMMARY
# ============================================================
print(f"\n{'='*50}")
print(f"  PASSED: {passed}  |  FAILED: {failed}  |  TOTAL: {passed+failed}")
print(f"{'='*50}")
if errors:
    for name, msg in errors:
        print(f"  ✗ {name}: {msg}")
sys.exit(0 if failed == 0 else 1)
