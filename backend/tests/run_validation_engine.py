"""Inline test runner for validation engine (no pytest needed)."""
import sys, uuid
from datetime import date
from decimal import Decimal

sys.path.insert(0, ".")
from app.services.validation_engine_v2 import *  # noqa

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

def make_ln(**kw):
    d = dict(line_number=1, description="Server HW", item_code="8471",
        quantity=Decimal("2"), unit_price=Decimal("5000.00"),
        line_total=Decimal("10000.00"), vat_category="S",
        vat_rate=Decimal("5.00"), vat_amount=Decimal("500.00"),
        discount_amount=Decimal("0"))
    d.update(kw)
    return LineData(**d)

def make_inv(**kw):
    d = dict(invoice_id=str(uuid.uuid4()), invoice_number="INV-2026-0001",
        document_type_code="380", invoice_date=date(2026,2,15),
        currency_code="AED", subtotal=Decimal("10000.00"),
        total_vat=Decimal("500.00"), total_amount=Decimal("10500.00"),
        buyer_name="Gulf Petroleum", buyer_trn="100345678901234",
        seller_trn="100234567890003", lines=[make_ln()],
        ubl_xml="<Invoice>"+"x"*200+"</Invoice>",
        crypto_stamp="a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6")
    d.update(kw)
    return InvoiceData(**d)

def chk(rule_id, inv, expect):
    r = validate_invoice(inv)
    res = next(x for x in r.results if x.rule_id == rule_id)
    if res.passed != expect:
        raise AssertionError(f"expected {expect}, got {res.passed}: {res.error_message}")

class AssertionError(Exception): pass

# === PINT RULES ===
print("=== PINT RULES (20 tests) ===")

def t1(): chk("PINT-001", make_inv(), True)

if __name__ == "__main__":
    run_test("PINT-001 valid", t1)

    def t2(): chk("PINT-001", make_inv(invoice_number=""), False)
    run_test("PINT-001 empty", t2)

    def t3(): chk("PINT-001", make_inv(invoice_number="X"*95), False)
    run_test("PINT-001 too long", t3)

    def t4(): chk("PINT-001", make_inv(invoice_number="X"*94), True)
    run_test("PINT-001 max ok", t4)

    def t5(): chk("PINT-002", make_inv(), True)
    run_test("PINT-002 valid", t5)

    def t6(): chk("PINT-002", make_inv(invoice_date=None), False)
    run_test("PINT-002 missing", t6)

    def t7(): chk("PINT-003", make_inv(document_type_code="380"), True)
    run_test("PINT-003 380", t7)

    def t8(): chk("PINT-003", make_inv(document_type_code="381"), True)
    run_test("PINT-003 381", t8)

    def t9(): chk("PINT-003", make_inv(document_type_code="383"), True)
    run_test("PINT-003 383", t9)

    def t10(): chk("PINT-003", make_inv(document_type_code="999"), False)
    run_test("PINT-003 999", t10)

    def t11(): chk("PINT-005", make_inv(currency_code="AED"), True)
    run_test("PINT-005 AED", t11)

    def t12(): chk("PINT-005", make_inv(currency_code="USD"), True)
    run_test("PINT-005 USD", t12)

    def t13(): chk("PINT-005", make_inv(currency_code="XYZ"), False)
    run_test("PINT-005 XYZ", t13)

    def t14(): chk("PINT-024", make_inv(), True)
    run_test("PINT-024 default", t14)

    def t15():
        inv = make_inv(); inv.spec_id = ""
        chk("PINT-024", inv, False)
    run_test("PINT-024 missing", t15)

    def t16(): chk("PINT-006", make_inv(), True)
    run_test("PINT-006 with lines", t16)

    def t17(): chk("PINT-006", make_inv(lines=[]), False)
    run_test("PINT-006 no lines", t17)

    def t18(): chk("PINT-007", make_inv(), True)
    run_test("PINT-007 positive", t18)

    def t19(): chk("PINT-007", make_inv(total_amount=Decimal("-100")), False)
    run_test("PINT-007 negative 380", t19)

    def t20(): chk("PINT-007", make_inv(total_amount=Decimal("-100"), document_type_code="381"), True)
    run_test("PINT-007 negative 381 ok", t20)

    # === FTA RULES ===
    print("\n=== FTA RULES (13 tests) ===")

    def t21(): chk("FTA-001", make_inv(), True)
    run_test("FTA-001 valid", t21)

    def t22(): chk("FTA-001", make_inv(seller_trn="200234567890003"), False)
    run_test("FTA-001 bad prefix", t22)

    def t23(): chk("FTA-001", make_inv(seller_trn="10023456789"), False)
    run_test("FTA-001 short", t23)

    def t24(): chk("FTA-001", make_inv(seller_trn=None), False)
    run_test("FTA-001 missing", t24)

    def t25(): chk("FTA-002", make_inv(), True)
    run_test("FTA-002 valid", t25)

    def t26(): chk("FTA-002", make_inv(buyer_trn=None), True)
    run_test("FTA-002 B2C ok", t26)

    def t27(): chk("FTA-002", make_inv(buyer_trn="999123456789012"), False)
    run_test("FTA-002 invalid", t27)

    def t28(): chk("FTA-003", make_inv(), True)
    run_test("FTA-003 5%", t28)

    def t29():
        ln = make_ln(vat_rate=Decimal("0"), vat_amount=Decimal("0"))
        chk("FTA-003", make_inv(total_vat=Decimal("0"), total_amount=Decimal("10000.00"), lines=[ln]), True)
    run_test("FTA-003 0%", t29)

    def t30():
        ln = make_ln(vat_rate=Decimal("10.00"))
        chk("FTA-003", make_inv(lines=[ln]), False)
    run_test("FTA-003 10% bad", t30)

    def t31(): chk("FTA-004", make_inv(), True)
    run_test("FTA-004 correct", t31)

    def t32(): chk("FTA-004", make_inv(subtotal=Decimal("99999.99")), False)
    run_test("FTA-004 wrong sub", t32)

    def t33(): chk("FTA-004", make_inv(total_amount=Decimal("1.00")), False)
    run_test("FTA-004 wrong total", t33)

    def t34(): chk("FTA-005", make_inv(), True)
    run_test("FTA-005 correct", t34)

    def t35(): chk("FTA-005", make_inv(total_vat=Decimal("999.99")), False)
    run_test("FTA-005 wrong vat", t35)

    # === PEPPOL RULES ===
    print("\n=== PEPPOL RULES (10 tests) ===")

    def t36(): chk("PEP-001", make_inv(), True)
    run_test("PEP-001 valid", t36)

    def t37(): chk("PEP-001", make_inv(crypto_stamp=None), False)
    run_test("PEP-001 missing", t37)

    def t38(): chk("PEP-002", make_inv(), True)
    run_test("PEP-002 valid", t38)

    def t39(): chk("PEP-002", make_inv(ubl_xml=None), False)
    run_test("PEP-002 missing", t39)

    def t40(): chk("PEP-003", make_inv(currency_code="AED"), True)
    run_test("PEP-003 AED ok", t40)

    def t41(): chk("PEP-003", make_inv(currency_code="USD", exchange_rate=Decimal("3.6725")), True)
    run_test("PEP-003 USD+rate", t41)

    def t42(): chk("PEP-003", make_inv(currency_code="USD", exchange_rate=None), False)
    run_test("PEP-003 USD no rate", t42)

    def t43(): chk("PEP-004", make_inv(), True)
    run_test("PEP-004 with codes", t43)

    def t44(): chk("PEP-004", make_inv(lines=[make_ln(item_code=None)]), False)
    run_test("PEP-004 missing code", t44)

    def t45():
        inv = make_inv(crypto_stamp=None, ubl_xml=None)
        r = validate_invoice(inv, skip_peppol=True)
        ids = [x.rule_id for x in r.results]
        if "PEP-001" in ids: raise AssertionError("PEP-001 should be skipped")
        if "PEP-002" in ids: raise AssertionError("PEP-002 should be skipped")
        if "PEP-003" not in ids: raise AssertionError("PEP-003 should still run")
        if "PEP-004" not in ids: raise AssertionError("PEP-004 should still run")
    run_test("skip_peppol flag", t45)

    # === REPORT ===
    print("\n=== REPORT (4 tests) ===")

    def t46():
        r = validate_invoice(make_inv())
        if not r.passed: raise AssertionError("should pass")
        if r.critical_failures != 0: raise AssertionError(f"crit={r.critical_failures}")
        if r.next_state != "VALIDATED": raise AssertionError(f"state={r.next_state}")
        if r.total_rules != 16: raise AssertionError(f"rules={r.total_rules}")
    run_test("fully valid", t46)

    def t47():
        r = validate_invoice(make_inv(crypto_stamp=None, ubl_xml=None), skip_peppol=True)
        if r.total_rules != 14: raise AssertionError(f"rules={r.total_rules}")
    run_test("skip count 14", t47)

    def t48():
        r = validate_invoice(make_inv(invoice_number=""), skip_peppol=True)
        if r.passed: raise AssertionError("should fail")
        if r.next_state != "EXCEPTION": raise AssertionError(f"state={r.next_state}")
    run_test("critical->exception", t48)

    def t49():
        s = validate_invoice(make_inv()).summary()
        if "passed" not in s or "next_state" not in s: raise AssertionError("missing keys")
    run_test("summary dict", t49)

    # === STATE MACHINE ===
    print("\n=== STATE MACHINE (17 tests) ===")

    def sm(f, t, expect):
        got = can_transition(f, t)
        if got != expect: raise AssertionError(f"can_transition({f},{t})={got}, expected {expect}")

    def t50(): sm("RECEIVED","VALIDATING",True)
    run_test("RECEIVED->VALIDATING", t50)
    def t51(): sm("VALIDATING","VALIDATED",True)
    run_test("VALIDATING->VALIDATED", t51)
    def t52(): sm("VALIDATING","EXCEPTION",True)
    run_test("VALIDATING->EXCEPTION", t52)
    def t53(): sm("EXCEPTION","VALIDATING",True)
    run_test("EXCEPTION->VALIDATING", t53)
    def t54(): sm("VALIDATED","READY",True)
    run_test("VALIDATED->READY", t54)
    def t55(): sm("READY","SUBMITTED",True)
    run_test("READY->SUBMITTED", t55)
    def t56(): sm("SUBMITTED","ACCEPTED",True)
    run_test("SUBMITTED->ACCEPTED", t56)
    def t57(): sm("SUBMITTED","REJECTED",True)
    run_test("SUBMITTED->REJECTED", t57)
    def t58(): sm("REJECTED","VALIDATING",True)
    run_test("REJECTED->VALIDATING", t58)
    def t59(): sm("ACCEPTED","ARCHIVED",True)
    run_test("ACCEPTED->ARCHIVED", t59)

    def t60():
        if not is_terminal("ARCHIVED"): raise AssertionError("not terminal")
        if len(get_allowed_transitions("ARCHIVED")) != 0: raise AssertionError("has transitions")
    run_test("ARCHIVED terminal", t60)

    def t61():
        if not is_terminal("CANCELLED"): raise AssertionError("not terminal")
    run_test("CANCELLED terminal", t61)

    def t62(): sm("RECEIVED","ACCEPTED",False)
    run_test("RECEIVED!->ACCEPTED", t62)
    def t63(): sm("ARCHIVED","RECEIVED",False)
    run_test("ARCHIVED!->RECEIVED", t63)

    def t64():
        tr = get_trigger("RECEIVED","VALIDATING")
        if tr != "validation_started": raise AssertionError(f"trigger={tr}")
    run_test("trigger label", t64)

    def t65():
        for s in InvoiceState:
            if s.value not in STATE_TRANSITIONS: raise AssertionError(f"{s.value} missing")
    run_test("all states covered", t65)

    def t66():
        for fs, targets in STATE_TRANSITIONS.items():
            if fs in targets: raise AssertionError(f"{fs} self-transition")
    run_test("no self transitions", t66)

    # === ORCHESTRATOR ===
    print("\n=== ORCHESTRATOR (4 tests) ===")

    def t67():
        o = run_validation(make_inv(), "VALIDATING", skip_peppol=True)
        if o.new_state != "VALIDATED": raise AssertionError(f"state={o.new_state}")
        if not o.report.passed: raise AssertionError("should pass")
        if len(o.exceptions_to_create) != 0: raise AssertionError("no exceptions expected")
    run_test("valid->VALIDATED", t67)

    def t68():
        o = run_validation(make_inv(invoice_number="", seller_trn="bad"), "VALIDATING", skip_peppol=True)
        if o.new_state != "EXCEPTION": raise AssertionError(f"state={o.new_state}")
        if o.report.passed: raise AssertionError("should fail")
        if len(o.exceptions_to_create) == 0: raise AssertionError("exceptions expected")
    run_test("invalid->EXCEPTION", t68)

    def t69():
        o = run_validation(make_inv(invoice_number=""), "VALIDATING", skip_peppol=True)
        exc = o.exceptions_to_create[0]
        if exc["status"] != "OPEN": raise AssertionError(f"status={exc['status']}")
        if "rule_id" not in exc["details"]: raise AssertionError("missing rule_id")
    run_test("exception structure", t69)

    def t70():
        o = run_validation(make_inv(), "ARCHIVED", skip_peppol=True)
        if o.state_transition_allowed: raise AssertionError("should be blocked")
        if o.new_state != "ARCHIVED": raise AssertionError(f"state={o.new_state}")
    run_test("blocked from terminal", t70)

    # === EDGE CASES ===
    print("\n=== EDGE CASES (4 tests) ===")

    def t71():
        lines = [
            make_ln(line_number=1, quantity=Decimal("10"), unit_price=Decimal("100"),
                    line_total=Decimal("1000.00"), vat_rate=Decimal("5"), vat_amount=Decimal("50.00")),
            make_ln(line_number=2, quantity=Decimal("5"), unit_price=Decimal("200"),
                    line_total=Decimal("1000.00"), vat_rate=Decimal("0"), vat_amount=Decimal("0.00"), item_code="4901"),
            make_ln(line_number=3, quantity=Decimal("1"), unit_price=Decimal("500.50"),
                    line_total=Decimal("500.50"), vat_rate=Decimal("5"), vat_amount=Decimal("25.03"), item_code="8523"),
        ]
        inv = make_inv(subtotal=Decimal("2500.50"), total_vat=Decimal("75.03"),
                       total_amount=Decimal("2575.53"), lines=lines)
        r = validate_invoice(inv, skip_peppol=True)
        if not next(x for x in r.results if x.rule_id=="FTA-004").passed: raise AssertionError("FTA-004 failed")
        if not next(x for x in r.results if x.rule_id=="FTA-005").passed: raise AssertionError("FTA-005 failed")
    run_test("multi-line arithmetic", t71)

    def t72():
        ln = make_ln(quantity=Decimal("1"), unit_price=Decimal("50000000.00"),
                     line_total=Decimal("50000000.00"), vat_rate=Decimal("5"),
                     vat_amount=Decimal("2500000.00"))
        inv = make_inv(subtotal=Decimal("50000000.00"), total_vat=Decimal("2500000.00"),
                       total_amount=Decimal("52500000.00"), lines=[ln])
        r = validate_invoice(inv, skip_peppol=True)
        if not r.passed: raise AssertionError("50M should pass")
    run_test("50M AED invoice", t72)

    def t73():
        d = {"invoice_number":"TEST-001", "document_type_code":"380",
             "invoice_date":date(2026,1,1), "currency_code":"AED",
             "subtotal":1000, "total_vat":50, "total_amount":1050,
             "buyer_trn":"100345678901234", "seller_trn":"100234567890003",
             "lines":[{"description":"Test","item_code":"1234","quantity":1,
                       "unit_price":1000,"line_total":1000,"vat_rate":5,"vat_amount":50}]}
        inv = InvoiceData.from_dict(d)
        if inv.invoice_number != "TEST-001": raise AssertionError("wrong number")
        r = validate_invoice(inv, skip_peppol=True)
        if not r.passed: raise AssertionError("from_dict should pass")
    run_test("from_dict constructor", t73)

    def t74():
        if len(RULE_REGISTRY) != 16: raise AssertionError(f"count={len(RULE_REGISTRY)}")
        for prefix, count in [("PINT",7),("FTA",5),("PEP",4)]:
            actual = sum(1 for r in RULE_REGISTRY if r.rule_id.startswith(prefix))
            if actual != count: raise AssertionError(f"{prefix}: {actual} != {count}")
    run_test("16 rules in registry", t74)

    # === SUMMARY ===
    print(f"\n{'='*50}")
    print(f"  PASSED: {passed}  |  FAILED: {failed}  |  TOTAL: {passed+failed}")
    print(f"{'='*50}")
    if errors:
        for name, msg in errors:
            print(f"  ✗ {name}: {msg}")
    sys.exit(0 if failed == 0 else 1)
