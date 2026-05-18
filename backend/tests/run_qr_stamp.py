"""
QR Code & Crypto Stamp — Test Suite
48 tests covering:
  - TLV encoding/decoding (8 tests)
  - ECDSA signing/verification (8 tests)
  - QR matrix generation (8 tests)
  - QR SVG output (4 tests)
  - QRPayload roundtrip (6 tests)
  - Full stamp pipeline (8 tests)
  - Edge cases (6 tests)
"""
import sys, base64, hashlib
from datetime import datetime, timezone
from decimal import Decimal

from qr_stamp import (
    tlv_encode, tlv_encode_bytes, tlv_decode, QRPayload,
    InvoiceSigner, generate_qr_matrix, matrix_to_svg, matrix_to_text,
    stamp_invoice, StampResult,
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

SAMPLE_HASH = hashlib.sha256(b"test invoice xml").hexdigest()


# ============================================================
# 1. TLV ENCODING (8 tests)
# ============================================================
print("=== TLV ENCODING (8 tests) ===")

def t1():
    r = tlv_encode(1, "Aarama")
    if r[0] != 1: raise Exception(f"Tag should be 1, got {r[0]}")
    if r[1] != 6: raise Exception(f"Length should be 6, got {r[1]}")
    if r[2:] != b"Aarama": raise Exception("Value mismatch")
run_test("basic TLV encode", t1)

def t2():
    r = tlv_encode(2, "100234567890003")
    decoded = tlv_decode(r)
    if len(decoded) != 1: raise Exception(f"Expected 1 tag, got {len(decoded)}")
    tag, val = decoded[0]
    if tag != 2: raise Exception(f"Tag={tag}")
    if val != b"100234567890003": raise Exception(f"Val={val}")
run_test("TLV encode-decode roundtrip", t2)

def t3():
    a = tlv_encode(1, "Aarama")
    b = tlv_encode(2, "100234567890003")
    c = tlv_encode(3, "2026-02-15T12:00:00Z")
    combined = a + b + c
    decoded = tlv_decode(combined)
    if len(decoded) != 3: raise Exception(f"Expected 3, got {len(decoded)}")
    if decoded[0][0] != 1 or decoded[1][0] != 2 or decoded[2][0] != 3:
        raise Exception("Tag order wrong")
run_test("multi-tag TLV", t3)

def t4():
    r = tlv_encode_bytes(7, b"\x00\x01\x02\xff")
    decoded = tlv_decode(r)
    if decoded[0][1] != b"\x00\x01\x02\xff": raise Exception("Binary mismatch")
run_test("binary TLV encode", t4)

def t5():
    # Empty string
    r = tlv_encode(1, "")
    if r[1] != 0: raise Exception(f"Length should be 0, got {r[1]}")
    decoded = tlv_decode(r)
    if decoded[0][1] != b"": raise Exception("Should decode to empty")
run_test("empty value TLV", t5)

def t6():
    # Unicode characters
    r = tlv_encode(1, "شركة عراما")
    decoded = tlv_decode(r)
    if decoded[0][1].decode("utf-8") != "شركة عراما": raise Exception("Unicode mismatch")
run_test("Unicode TLV (Arabic)", t6)

def t7():
    # Maximum tag value
    r = tlv_encode(255, "test")
    decoded = tlv_decode(r)
    if decoded[0][0] != 255: raise Exception(f"Tag={decoded[0][0]}")
run_test("max tag value 255", t7)

def t8():
    # All 8 PINT AE tags
    payload = b""
    for tag, val in [(1,"Seller"),(2,"100234567890003"),(3,"2026-01-01"),(4,"10500"),(5,"500")]:
        payload += tlv_encode(tag, val)
    payload += tlv_encode(6, "abc123hash")
    payload += tlv_encode_bytes(7, b"\x01\x02")
    payload += tlv_encode_bytes(8, b"\x03\x04")
    decoded = tlv_decode(payload)
    if len(decoded) != 8: raise Exception(f"Expected 8 tags, got {len(decoded)}")
run_test("all 8 PINT AE tags", t8)


# ============================================================
# 2. ECDSA SIGNING (8 tests)
# ============================================================
print("\n=== ECDSA SIGNING (8 tests) ===")

def t9():
    signer = InvoiceSigner()
    sig = signer.sign(b"hello world")
    if len(sig) == 0: raise Exception("Empty signature")
run_test("sign produces bytes", t9)

def t10():
    signer = InvoiceSigner()
    data = b"hello world"
    sig = signer.sign(data)
    if not signer.verify(data, sig): raise Exception("Verification failed")
run_test("sign-verify roundtrip", t10)

def t11():
    signer = InvoiceSigner()
    data = b"hello world"
    sig = signer.sign(data)
    if signer.verify(b"different data", sig): raise Exception("Should fail for wrong data")
run_test("verify rejects wrong data", t11)

def t12():
    signer = InvoiceSigner()
    sig = signer.sign_invoice_hash(SAMPLE_HASH)
    ok = signer.verify(bytes.fromhex(SAMPLE_HASH), sig)
    if not ok: raise Exception("Hash signature verification failed")
run_test("sign_invoice_hash", t12)

def t13():
    signer = InvoiceSigner()
    pub_der = signer.get_public_key_der()
    if len(pub_der) < 50: raise Exception(f"Public key too short: {len(pub_der)}")
run_test("public key DER export", t13)

def t14():
    signer = InvoiceSigner()
    pem = signer.get_public_key_pem()
    if b"BEGIN PUBLIC KEY" not in pem: raise Exception("Not PEM format")
run_test("public key PEM export", t14)

def t15():
    signer = InvoiceSigner()
    priv_pem = signer.get_private_key_pem()
    if b"BEGIN PRIVATE KEY" not in priv_pem: raise Exception("Not PEM format")
    # Reload from PEM
    signer2 = InvoiceSigner.from_pem(priv_pem)
    data = b"test data"
    sig = signer.sign(data)
    if not signer2.verify(data, sig): raise Exception("Reloaded key can't verify")
run_test("PEM export-import roundtrip", t15)

def t16():
    # Two different signers should produce different signatures
    s1 = InvoiceSigner()
    s2 = InvoiceSigner()
    data = b"same data"
    sig1 = s1.sign(data)
    sig2 = s2.sign(data)
    if sig1 == sig2: raise Exception("Different keys should produce different sigs")
run_test("different keys produce different sigs", t16)


# ============================================================
# 3. QR MATRIX GENERATION (8 tests)
# ============================================================
print("\n=== QR MATRIX (8 tests) ===")

def t17():
    matrix = generate_qr_matrix(b"Hello")
    if not isinstance(matrix, list): raise Exception("Not a list")
    if not isinstance(matrix[0], list): raise Exception("Not a 2D list")
run_test("returns 2D list", t17)

def t18():
    matrix = generate_qr_matrix(b"Hello")
    size = len(matrix)
    if size < 21: raise Exception(f"Too small: {size}")
    if len(matrix[0]) != size: raise Exception("Not square")
run_test("square matrix >= 21", t18)

def t19():
    matrix = generate_qr_matrix(b"Hello")
    for row in matrix:
        for cell in row:
            if cell not in (0, 1): raise Exception(f"Cell value {cell} not 0 or 1")
run_test("cells are 0 or 1", t19)

def t20():
    # Finder pattern: top-left 7x7 should have specific pattern
    matrix = generate_qr_matrix(b"Test")
    # Top-left corner should be dark
    if matrix[0][0] != 1: raise Exception("Top-left finder should be dark")
    # Center of finder should be dark
    if matrix[3][3] != 1: raise Exception("Center of finder should be dark")
run_test("finder pattern present", t20)

def t21():
    m1 = generate_qr_matrix(b"A")
    m2 = generate_qr_matrix(b"A" * 100)
    if len(m2) <= len(m1): raise Exception("Larger data should produce larger QR")
run_test("larger data = larger version", t21)

def t22():
    m1 = generate_qr_matrix(b"Test123")
    m2 = generate_qr_matrix(b"Test123")
    if m1 != m2: raise Exception("Same data should produce same matrix")
run_test("deterministic output", t22)

def t23():
    # Version 1 = 21x21
    matrix = generate_qr_matrix(b"Hi")
    if len(matrix) != 21: raise Exception(f"Expected 21, got {len(matrix)}")
run_test("version 1 = 21x21", t23)

def t24():
    # Should handle the typical TLV payload size (~200-400 bytes)
    payload = b"A" * 300
    matrix = generate_qr_matrix(payload)
    if len(matrix) < 21: raise Exception("Failed for 300-byte payload")
run_test("300-byte payload", t24)


# ============================================================
# 4. QR SVG OUTPUT (4 tests)
# ============================================================
print("\n=== QR SVG (4 tests) ===")

def t25():
    matrix = generate_qr_matrix(b"Test")
    svg = matrix_to_svg(matrix)
    if "<svg" not in svg: raise Exception("Not SVG")
    if "</svg>" not in svg: raise Exception("SVG not closed")
run_test("SVG output", t25)

def t26():
    matrix = generate_qr_matrix(b"Test")
    svg = matrix_to_svg(matrix, module_size=8)
    if 'fill="black"' not in svg: raise Exception("No black modules")
    if 'fill="white"' not in svg: raise Exception("No white background")
run_test("SVG has black and white", t26)

def t27():
    matrix = generate_qr_matrix(b"Test")
    text = matrix_to_text(matrix)
    if "██" not in text: raise Exception("No dark modules in text")
    if len(text.strip()) == 0: raise Exception("Empty text output")
run_test("text output", t27)

def t28():
    matrix = generate_qr_matrix(b"Test")
    svg = matrix_to_svg(matrix, module_size=4, quiet_zone=4)
    size = len(matrix)
    expected_viewbox = (size + 8) * 4  # quiet_zone * 2 * module_size
    if f'viewBox="0 0 {expected_viewbox} {expected_viewbox}"' not in svg:
        raise Exception(f"Wrong viewBox, expected {expected_viewbox}")
run_test("SVG viewBox correct", t28)


# ============================================================
# 5. QR PAYLOAD ROUNDTRIP (6 tests)
# ============================================================
print("\n=== QR PAYLOAD (6 tests) ===")

def t29():
    p = QRPayload(seller_name="Aarama", seller_trn="100234567890003",
                  timestamp="2026-02-15T12:00:00Z", total_amount="10500.00",
                  vat_amount="500.00")
    b64 = p.to_base64()
    if len(b64) == 0: raise Exception("Empty base64")
run_test("payload to base64", t29)

def t30():
    p = QRPayload(seller_name="Aarama Ventures LLP", seller_trn="100234567890003",
                  timestamp="2026-02-15T12:00:00Z", total_amount="10500.00",
                  vat_amount="500.00")
    b64 = p.to_base64()
    p2 = QRPayload.from_base64(b64)
    if p2.seller_name != "Aarama Ventures LLP": raise Exception(f"Name: {p2.seller_name}")
    if p2.seller_trn != "100234567890003": raise Exception(f"TRN: {p2.seller_trn}")
    if p2.total_amount != "10500.00": raise Exception(f"Amount: {p2.total_amount}")
run_test("base64 roundtrip", t30)

def t31():
    signer = InvoiceSigner()
    sig = signer.sign(b"test")
    pub = signer.get_public_key_der()
    p = QRPayload(seller_name="Test", seller_trn="100234567890003",
                  timestamp="2026-01-01", total_amount="100", vat_amount="5",
                  xml_hash=SAMPLE_HASH, signature=sig, public_key=pub)
    b64 = p.to_base64()
    p2 = QRPayload.from_base64(b64)
    if p2.xml_hash != SAMPLE_HASH: raise Exception("Hash mismatch")
    if p2.signature != sig: raise Exception("Signature mismatch")
    if p2.public_key != pub: raise Exception("Key mismatch")
run_test("roundtrip with signature + key", t31)

def t32():
    p = QRPayload(seller_name="شركة عراما", seller_trn="100234567890003",
                  timestamp="2026-02-15", total_amount="10500", vat_amount="500")
    b64 = p.to_base64()
    p2 = QRPayload.from_base64(b64)
    if p2.seller_name != "شركة عراما": raise Exception("Arabic name lost")
run_test("Arabic seller name roundtrip", t32)

def t33():
    p = QRPayload(seller_name="", seller_trn="", timestamp="",
                  total_amount="0", vat_amount="0")
    b64 = p.to_base64()
    p2 = QRPayload.from_base64(b64)
    if p2.seller_name != "": raise Exception("Should be empty")
run_test("empty fields roundtrip", t33)

def t34():
    p = QRPayload(seller_name="Test", seller_trn="100234567890003",
                  timestamp="2026-01-01", total_amount="52500000.00",
                  vat_amount="2500000.00")
    raw = p.encode()
    if len(raw) > 200: raise Exception(f"Payload too large without sig: {len(raw)}")
run_test("payload size reasonable", t34)


# ============================================================
# 6. FULL STAMP PIPELINE (8 tests)
# ============================================================
print("\n=== STAMP PIPELINE (8 tests) ===")

def t35():
    result = stamp_invoice(
        seller_name="Aarama", seller_trn="100234567890003",
        total_amount=Decimal("10500"), vat_amount=Decimal("500"),
        xml_hash=SAMPLE_HASH)
    if not isinstance(result, StampResult): raise Exception("Wrong type")
run_test("stamp returns StampResult", t35)

def t36():
    r = stamp_invoice(seller_name="Aarama", seller_trn="100234567890003",
                      total_amount=Decimal("10500"), vat_amount=Decimal("500"),
                      xml_hash=SAMPLE_HASH)
    if not r.verified: raise Exception("Self-verification failed")
run_test("self-verification passes", t36)

def t37():
    r = stamp_invoice(seller_name="Aarama", seller_trn="100234567890003",
                      total_amount=Decimal("10500"), vat_amount=Decimal("500"),
                      xml_hash=SAMPLE_HASH)
    if len(r.crypto_stamp) != 64: raise Exception(f"Stamp len={len(r.crypto_stamp)}")
run_test("crypto_stamp is 64-char hex", t37)

def t38():
    r = stamp_invoice(seller_name="Aarama", seller_trn="100234567890003",
                      total_amount=Decimal("10500"), vat_amount=Decimal("500"),
                      xml_hash=SAMPLE_HASH)
    if r.xml_hash != SAMPLE_HASH: raise Exception("Hash not preserved")
run_test("xml_hash preserved", t38)

def t39():
    r = stamp_invoice(seller_name="Aarama", seller_trn="100234567890003",
                      total_amount=Decimal("10500"), vat_amount=Decimal("500"),
                      xml_hash=SAMPLE_HASH)
    if "<svg" not in r.qr_svg: raise Exception("QR SVG missing")
run_test("QR SVG generated", t39)

def t40():
    r = stamp_invoice(seller_name="Aarama", seller_trn="100234567890003",
                      total_amount=Decimal("10500"), vat_amount=Decimal("500"),
                      xml_hash=SAMPLE_HASH)
    # Decode the QR payload and verify fields
    p = QRPayload.from_base64(r.qr_base64)
    if p.seller_name != "Aarama": raise Exception(f"Name: {p.seller_name}")
    if p.seller_trn != "100234567890003": raise Exception(f"TRN: {p.seller_trn}")
    if p.total_amount != "10500": raise Exception(f"Amount: {p.total_amount}")
    if p.vat_amount != "500": raise Exception(f"VAT: {p.vat_amount}")
run_test("QR payload decodable", t40)

def t41():
    # Persistent signer — sign multiple invoices
    signer = InvoiceSigner()
    r1 = stamp_invoice("Aarama", "100234567890003", Decimal("1000"), Decimal("50"),
                       SAMPLE_HASH, signer=signer)
    h2 = hashlib.sha256(b"second invoice").hexdigest()
    r2 = stamp_invoice("Aarama", "100234567890003", Decimal("2000"), Decimal("100"),
                       h2, signer=signer)
    if r1.crypto_stamp == r2.crypto_stamp: raise Exception("Stamps should differ")
    if not r1.verified or not r2.verified: raise Exception("Both should verify")
run_test("persistent signer multi-invoice", t41)

def t42():
    ts = "2026-02-15T12:00:00+04:00"
    r = stamp_invoice("Aarama", "100234567890003", Decimal("10500"), Decimal("500"),
                      SAMPLE_HASH, timestamp=ts)
    p = QRPayload.from_base64(r.qr_base64)
    if p.timestamp != ts: raise Exception(f"Timestamp: {p.timestamp}")
run_test("custom timestamp", t42)


# ============================================================
# 7. EDGE CASES (6 tests)
# ============================================================
print("\n=== EDGE CASES (6 tests) ===")

def t43():
    # Very large amount
    r = stamp_invoice("Aarama", "100234567890003",
                      Decimal("999999999.99"), Decimal("49999999.99"), SAMPLE_HASH)
    if not r.verified: raise Exception("Large amount failed")
run_test("billion AED invoice", t43)

def t44():
    # Zero amount
    r = stamp_invoice("Aarama", "100234567890003",
                      Decimal("0"), Decimal("0"), SAMPLE_HASH)
    if not r.verified: raise Exception("Zero amount failed")
run_test("zero amount", t44)

def t45():
    # Long seller name
    r = stamp_invoice("A" * 200, "100234567890003",
                      Decimal("1000"), Decimal("50"), SAMPLE_HASH)
    p = QRPayload.from_base64(r.qr_base64)
    if p.seller_name != "A" * 200: raise Exception("Long name truncated")
run_test("200-char seller name", t45)

def t46():
    # Arabic seller name
    r = stamp_invoice("شركة عراما للتقنية", "100234567890003",
                      Decimal("10500"), Decimal("500"), SAMPLE_HASH)
    p = QRPayload.from_base64(r.qr_base64)
    if "عراما" not in p.seller_name: raise Exception("Arabic lost")
run_test("Arabic seller name", t46)

def t47():
    # Verify the crypto_stamp changes when xml_hash changes
    h1 = hashlib.sha256(b"xml1").hexdigest()
    h2 = hashlib.sha256(b"xml2").hexdigest()
    signer = InvoiceSigner()
    r1 = stamp_invoice("A", "100234567890003", Decimal("100"), Decimal("5"), h1, signer=signer)
    r2 = stamp_invoice("A", "100234567890003", Decimal("100"), Decimal("5"), h2, signer=signer)
    if r1.crypto_stamp == r2.crypto_stamp: raise Exception("Stamps should differ for different XML")
run_test("different XML = different stamp", t47)

def t48():
    # Cross-verify: sign with one signer, verify decoded payload with another
    signer = InvoiceSigner()
    r = stamp_invoice("Aarama", "100234567890003", Decimal("10500"), Decimal("500"),
                      SAMPLE_HASH, signer=signer)
    # Decode payload, extract signature
    p = QRPayload.from_base64(r.qr_base64)
    # Verify using the original signer
    ok = signer.verify(bytes.fromhex(SAMPLE_HASH), p.signature)
    if not ok: raise Exception("Cross-verification failed")
run_test("decode QR + verify signature", t48)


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
