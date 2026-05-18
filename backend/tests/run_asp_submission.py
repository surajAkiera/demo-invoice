"""
ASP Submission Engine — Test Suite
56 tests covering:
  - Submission request/response (6 tests)
  - Sandbox transport (8 tests)
  - Peppol transport / AS4 payload (6 tests)
  - Retry engine (8 tests)
  - Full submission pipeline (8 tests)
  - Webhook handling (6 tests)
  - TDD reporting (8 tests)
  - State machine integration (6 tests)
"""
import sys, uuid, hashlib, json
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from asp_submission import (
    ASPProvider, ASPConfig, ASP_CONFIGS,
    SubmissionStatus, SubmissionRequest, SubmissionResponse,
    ASPTransport, SandboxTransport, PeppolTransport,
    RetryState, SubmissionOutcome,
    submit_invoice,
    parse_webhook, webhook_to_state_transition, WebhookEvent,
    TDDRecord, TDDReport, build_tdd_record,
    build_asp_submission_record,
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

def make_request(**kw):
    d = dict(
        invoice_id=str(uuid.uuid4()),
        invoice_number="INV-2026-0001",
        invoice_uuid=str(uuid.uuid4()),
        document_type_code="380",
        seller_trn="100234567890003",
        buyer_trn="100345678901234",
        currency_code="AED",
        total_amount=Decimal("10500.00"),
        total_vat=Decimal("500.00"),
        ubl_xml="<Invoice>" + "x" * 200 + "</Invoice>",
        crypto_stamp="a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6",
        qr_code_data="base64encodedqrdata",
    )
    d.update(kw)
    return SubmissionRequest(**d)


# ============================================================
# 1. REQUEST/RESPONSE (6 tests)
# ============================================================
print("=== REQUEST/RESPONSE (6 tests) ===")

def t1():
    r = make_request()
    if r.invoice_number != "INV-2026-0001": raise Exception("Wrong number")
    if r.total_amount != Decimal("10500.00"): raise Exception("Wrong amount")
run_test("request construction", t1)

def t2():
    r = SubmissionResponse(status=SubmissionStatus.ACCEPTED, asp_reference_id="REF-123")
    if not r.is_success: raise Exception("Should be success")
    if r.is_retriable: raise Exception("Should not be retriable")
run_test("response accepted = success", t2)

def t3():
    r = SubmissionResponse(status=SubmissionStatus.ERROR, error_code="E001")
    if r.is_success: raise Exception("Should not be success")
    if not r.is_retriable: raise Exception("Should be retriable")
run_test("response error = retriable", t3)

def t4():
    r = SubmissionResponse(status=SubmissionStatus.REJECTED)
    if r.is_success: raise Exception("Should not be success")
    if r.is_retriable: raise Exception("Rejected should not be retriable")
run_test("response rejected = not retriable", t4)

def t5():
    r = SubmissionResponse(status=SubmissionStatus.SENT)
    if not r.is_success: raise Exception("SENT should be success")
run_test("response sent = success", t5)

def t6():
    r = SubmissionResponse(status=SubmissionStatus.TIMED_OUT)
    if not r.is_retriable: raise Exception("Timeout should be retriable")
run_test("response timeout = retriable", t6)


# ============================================================
# 2. SANDBOX TRANSPORT (8 tests)
# ============================================================
print("\n=== SANDBOX TRANSPORT (8 tests) ===")

def t7():
    t = SandboxTransport()
    config = ASP_CONFIGS[ASPProvider.SANDBOX]
    req = make_request()
    resp = t.send(config, req)
    if resp.status != SubmissionStatus.ACCEPTED: raise Exception(f"Status: {resp.status}")
run_test("sandbox always accepts", t7)

def t8():
    t = SandboxTransport()
    config = ASP_CONFIGS[ASPProvider.SANDBOX]
    req = make_request()
    resp = t.send(config, req)
    if not resp.asp_reference_id: raise Exception("Missing ref ID")
    if not resp.asp_reference_id.startswith("ASP-"): raise Exception(f"Bad ref: {resp.asp_reference_id}")
run_test("sandbox generates ASP ref", t8)

def t9():
    t = SandboxTransport()
    config = ASP_CONFIGS[ASPProvider.SANDBOX]
    req = make_request()
    resp = t.send(config, req)
    if not resp.peppol_message_id: raise Exception("Missing Peppol ID")
    if not resp.peppol_message_id.startswith("urn:peppol:ae:"): raise Exception(f"Bad Peppol: {resp.peppol_message_id}")
run_test("sandbox generates Peppol ID", t9)

def t10():
    t = SandboxTransport()
    config = ASP_CONFIGS[ASPProvider.SANDBOX]
    req = make_request()
    resp = t.send(config, req)
    if not resp.fta_submission_id: raise Exception("Missing FTA ID")
    if not resp.fta_submission_id.startswith("FTA-"): raise Exception(f"Bad FTA: {resp.fta_submission_id}")
run_test("sandbox generates FTA ID", t10)

def t11():
    t = SandboxTransport()
    config = ASP_CONFIGS[ASPProvider.SANDBOX]
    resp = t.check_status(config, "ASP-REF-001")
    if resp.status != SubmissionStatus.ACCEPTED: raise Exception(f"Status: {resp.status}")
run_test("sandbox status check", t11)

def t12():
    t = SandboxTransport(fail_rate=1.0)  # 100% fail
    config = ASP_CONFIGS[ASPProvider.SANDBOX]
    req = make_request()
    resp = t.send(config, req)
    if resp.status != SubmissionStatus.ERROR: raise Exception(f"Should fail: {resp.status}")
run_test("sandbox 100% fail rate", t12)

def t13():
    t = SandboxTransport(fail_rate=0.0)  # 0% fail
    config = ASP_CONFIGS[ASPProvider.SANDBOX]
    # Send 10 invoices, all should succeed
    for i in range(10):
        req = make_request(invoice_id=str(uuid.uuid4()))
        resp = t.send(config, req)
        if resp.status != SubmissionStatus.ACCEPTED:
            raise Exception(f"Invoice {i} failed")
run_test("sandbox 0% fail rate x10", t13)

def t14():
    t = SandboxTransport()
    if t._call_count != 0: raise Exception("Should start at 0")
    t.send(ASP_CONFIGS[ASPProvider.SANDBOX], make_request())
    t.send(ASP_CONFIGS[ASPProvider.SANDBOX], make_request())
    if t._call_count != 2: raise Exception(f"Count: {t._call_count}")
run_test("sandbox call counter", t14)


# ============================================================
# 3. PEPPOL TRANSPORT (6 tests)
# ============================================================
print("\n=== PEPPOL TRANSPORT (6 tests) ===")

def t15():
    t = PeppolTransport()  # No http_send = dry run
    config = ASP_CONFIGS[ASPProvider.PEPPOL_AE]
    req = make_request()
    resp = t.send(config, req)
    if resp.status != SubmissionStatus.SENT: raise Exception(f"Status: {resp.status}")
run_test("peppol dry run = SENT", t15)

def t16():
    t = PeppolTransport()
    config = ASP_CONFIGS[ASPProvider.PEPPOL_AE]
    req = make_request()
    resp = t.send(config, req)
    payload = resp.raw_response
    if "messageId" not in payload: raise Exception("Missing messageId")
    if "collaborationInfo" not in payload: raise Exception("Missing collaborationInfo")
    if "payloadInfo" not in payload: raise Exception("Missing payloadInfo")
run_test("AS4 payload structure", t16)

def t17():
    t = PeppolTransport()
    config = ASP_CONFIGS[ASPProvider.PEPPOL_AE]
    req = make_request()
    resp = t.send(config, req)
    payload = resp.raw_response
    pi = payload["payloadInfo"]
    expected_hash = hashlib.sha256(req.ubl_xml.encode()).hexdigest()
    if pi["checksum"] != expected_hash: raise Exception("Checksum mismatch")
run_test("AS4 payload checksum", t17)

def t18():
    t = PeppolTransport()
    config = ASP_CONFIGS[ASPProvider.PEPPOL_AE]
    req = make_request()
    resp = t.send(config, req)
    payload = resp.raw_response
    if payload["from"]["partyId"] != req.seller_trn: raise Exception("Wrong sender")
    if payload["to"]["partyId"] != req.buyer_trn: raise Exception("Wrong receiver")
run_test("AS4 from/to parties", t18)

def t19():
    captured = {}
    def mock_http(url, headers, payload, timeout):
        captured["url"] = url
        captured["headers"] = headers
        return {"status": "accepted", "referenceId": "REAL-REF-001", "peppolMessageId": "urn:test"}

    config = ASPConfig(provider=ASPProvider.PEPPOL_AE, base_url="https://test.asp.ae",
                       api_key="test-key-123")
    t = PeppolTransport(http_send=mock_http)
    req = make_request()
    resp = t.send(config, req)
    if resp.status != SubmissionStatus.ACCEPTED: raise Exception(f"Status: {resp.status}")
    if resp.asp_reference_id != "REAL-REF-001": raise Exception(f"Ref: {resp.asp_reference_id}")
    if "test.asp.ae" not in captured["url"]: raise Exception(f"URL: {captured['url']}")
run_test("peppol with mock HTTP", t19)

def t20():
    def fail_http(url, headers, payload, timeout):
        raise ConnectionError("Network unreachable")

    config = ASP_CONFIGS[ASPProvider.PEPPOL_AE]
    t = PeppolTransport(http_send=fail_http)
    req = make_request()
    resp = t.send(config, req)
    if resp.status != SubmissionStatus.ERROR: raise Exception(f"Status: {resp.status}")
    if "Network unreachable" not in resp.error_message: raise Exception(f"Msg: {resp.error_message}")
run_test("peppol HTTP error handling", t20)


# ============================================================
# 4. RETRY ENGINE (8 tests)
# ============================================================
print("\n=== RETRY ENGINE (8 tests) ===")

def t21():
    r = RetryState(max_attempts=3)
    if not r.can_retry: raise Exception("Should be able to retry")
    if r.attempt != 0: raise Exception("Should start at 0")
run_test("initial retry state", t21)

def t22():
    r = RetryState(max_attempts=3)
    if r.backoff_secs != 30: raise Exception(f"First backoff: {r.backoff_secs}")
    r.attempt = 1
    if r.backoff_secs != 120: raise Exception(f"Second backoff: {r.backoff_secs}")
    r.attempt = 2
    if r.backoff_secs != 480: raise Exception(f"Third backoff: {r.backoff_secs}")
run_test("exponential backoff 30/120/480", t22)

def t23():
    r = RetryState(max_attempts=3)
    resp = SubmissionResponse(status=SubmissionStatus.ERROR, error_message="timeout")
    r.record_attempt(resp)
    if r.attempt != 1: raise Exception(f"Attempt: {r.attempt}")
    if len(r.history) != 1: raise Exception(f"History: {len(r.history)}")
    if r.next_retry_at is None: raise Exception("Should schedule retry")
run_test("record attempt", t23)

def t24():
    r = RetryState(max_attempts=3)
    for i in range(3):
        r.record_attempt(SubmissionResponse(status=SubmissionStatus.ERROR))
    if r.can_retry: raise Exception("Should be exhausted")
run_test("exhausted after max attempts", t24)

def t25():
    r = RetryState(max_attempts=1)
    if not r.can_retry: raise Exception("Should have 1 attempt")
    r.record_attempt(SubmissionResponse(status=SubmissionStatus.ERROR))
    if r.can_retry: raise Exception("Should be done")
run_test("single attempt limit", t25)

def t26():
    r = RetryState(max_attempts=3)
    r.record_attempt(SubmissionResponse(status=SubmissionStatus.ACCEPTED))
    if r.next_retry_at is not None: raise Exception("Success should not schedule retry")
run_test("success clears next_retry", t26)

def t27():
    r = RetryState(max_attempts=3)
    r.record_attempt(SubmissionResponse(status=SubmissionStatus.ERROR, error_code="E1", error_message="fail1"))
    r.record_attempt(SubmissionResponse(status=SubmissionStatus.ERROR, error_code="E2", error_message="fail2"))
    if len(r.history) != 2: raise Exception(f"History: {len(r.history)}")
    if r.history[0]["error_code"] != "E1": raise Exception("Wrong first error")
    if r.history[1]["error_code"] != "E2": raise Exception("Wrong second error")
run_test("history tracks all attempts", t27)

def t28():
    r = RetryState(max_attempts=3)
    r.record_attempt(SubmissionResponse(status=SubmissionStatus.ERROR))
    dt = r.next_retry_at
    if dt is None: raise Exception("Should have next_retry_at")
    now = datetime.now(timezone.utc)
    diff = (dt - now).total_seconds()
    if not (25 <= diff <= 140):  # ~30s for first, plus some tolerance
        raise Exception(f"Backoff diff: {diff}s")
run_test("next_retry_at in future", t28)


# ============================================================
# 5. FULL PIPELINE (8 tests)
# ============================================================
print("\n=== FULL PIPELINE (8 tests) ===")

def t29():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    if not outcome.success: raise Exception(f"Status: {outcome.final_status}")
run_test("sandbox submit succeeds", t29)

def t30():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    if outcome.asp_reference_id is None: raise Exception("Missing ref")
    if outcome.peppol_message_id is None: raise Exception("Missing Peppol ID")
    if outcome.fta_submission_id is None: raise Exception("Missing FTA ID")
run_test("sandbox returns all IDs", t30)

def t31():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    if outcome.new_invoice_state != "ACCEPTED": raise Exception(f"State: {outcome.new_invoice_state}")
    if outcome.trigger != "asp_accepted": raise Exception(f"Trigger: {outcome.trigger}")
run_test("sandbox -> ACCEPTED state", t31)

def t32():
    # Fail transport — all retries fail
    fail_transport = SandboxTransport(fail_rate=1.0)
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX, transport=fail_transport,
                             config=ASPConfig(provider=ASPProvider.SANDBOX, base_url="", max_retries=3))
    if outcome.success: raise Exception("Should fail")
    if outcome.retry_state.attempt != 3: raise Exception(f"Attempts: {outcome.retry_state.attempt}")
run_test("retry exhaustion after 3", t32)

def t33():
    fail_transport = SandboxTransport(fail_rate=1.0)
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX, transport=fail_transport,
                             config=ASPConfig(provider=ASPProvider.SANDBOX, base_url="", max_retries=3))
    if outcome.new_invoice_state != "ERROR": raise Exception(f"State: {outcome.new_invoice_state}")
    if outcome.trigger != "asp_error": raise Exception(f"Trigger: {outcome.trigger}")
run_test("failed -> ERROR state", t33)

def t34():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    if outcome.invoice_id != req.invoice_id: raise Exception("Invoice ID mismatch")
run_test("invoice_id preserved", t34)

def t35():
    # Peppol dry run
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.PEPPOL_AE)
    if outcome.final_status != SubmissionStatus.SENT: raise Exception(f"Status: {outcome.final_status}")
    if outcome.new_invoice_state != "SUBMITTED": raise Exception(f"State: {outcome.new_invoice_state}")
run_test("peppol dry run -> SUBMITTED", t35)

def t36():
    # Custom config
    config = ASPConfig(provider=ASPProvider.SANDBOX, base_url="https://custom.asp",
                       max_retries=1)
    req = make_request()
    outcome = submit_invoice(req, config=config)
    if not outcome.success: raise Exception("Should succeed")
run_test("custom config", t36)


# ============================================================
# 6. WEBHOOK HANDLING (6 tests)
# ============================================================
print("\n=== WEBHOOK HANDLING (6 tests) ===")

def t37():
    event = parse_webhook({
        "event": "submission.accepted",
        "referenceId": "ASP-REF-001",
        "invoiceUuid": "abc-123",
        "status": "accepted",
        "ftaSubmissionId": "FTA-001",
    })
    if event.event_type != "submission.accepted": raise Exception(f"Type: {event.event_type}")
    if event.status != SubmissionStatus.ACCEPTED: raise Exception(f"Status: {event.status}")
    if event.fta_submission_id != "FTA-001": raise Exception(f"FTA: {event.fta_submission_id}")
run_test("parse accepted webhook", t37)

def t38():
    event = parse_webhook({
        "event": "submission.rejected",
        "referenceId": "ASP-REF-002",
        "status": "rejected",
        "errorCode": "VAT_MISMATCH",
        "errorMessage": "VAT amount does not match",
    })
    if event.status != SubmissionStatus.REJECTED: raise Exception(f"Status: {event.status}")
    if event.error_code != "VAT_MISMATCH": raise Exception(f"Error: {event.error_code}")
run_test("parse rejected webhook", t38)

def t39():
    new_state, trigger = webhook_to_state_transition(
        WebhookEvent(event_type="submission.accepted", asp_reference_id="REF-1"))
    if new_state != "ACCEPTED": raise Exception(f"State: {new_state}")
    if trigger != "asp_accepted": raise Exception(f"Trigger: {trigger}")
run_test("webhook -> ACCEPTED transition", t39)

def t40():
    new_state, trigger = webhook_to_state_transition(
        WebhookEvent(event_type="submission.rejected", asp_reference_id="REF-2"))
    if new_state != "REJECTED": raise Exception(f"State: {new_state}")
run_test("webhook -> REJECTED transition", t40)

def t41():
    new_state, trigger = webhook_to_state_transition(
        WebhookEvent(event_type="submission.error", asp_reference_id="REF-3"))
    if new_state != "ERROR": raise Exception(f"State: {new_state}")
run_test("webhook -> ERROR transition", t41)

def t42():
    event = parse_webhook({"event": "unknown.event", "referenceId": "X"})
    new_state, trigger = webhook_to_state_transition(event)
    if new_state != "ERROR": raise Exception(f"Unknown should -> ERROR: {new_state}")
run_test("unknown webhook -> ERROR", t42)


# ============================================================
# 7. TDD REPORTING (8 tests)
# ============================================================
print("\n=== TDD REPORTING (8 tests) ===")

def make_tdd_record(**kw):
    d = dict(
        invoice_number="INV-001", invoice_uuid=str(uuid.uuid4()),
        document_type_code="380", invoice_date="2026-02-15",
        seller_trn="100234567890003", buyer_trn="100345678901234",
        currency_code="AED", subtotal=Decimal("10000"),
        total_vat=Decimal("500"), total_amount=Decimal("10500"),
        submission_status="ACCEPTED", asp_reference_id="REF-1",
        fta_submission_id="FTA-1", submitted_at="2026-02-15T12:00:00Z",
        accepted_at="2026-02-15T12:01:00Z", crypto_stamp="abc123")
    d.update(kw)
    return TDDRecord(**d)

def t43():
    r = make_tdd_record()
    if r.invoice_number != "INV-001": raise Exception("Wrong number")
    if r.total_amount != Decimal("10500"): raise Exception("Wrong amount")
run_test("TDD record construction", t43)

def t44():
    report = TDDReport(
        tenant_trn="100234567890003",
        report_period_from="2026-02-01",
        report_period_to="2026-02-28",
        records=[
            make_tdd_record(invoice_number="INV-001", submission_status="ACCEPTED"),
            make_tdd_record(invoice_number="INV-002", submission_status="ACCEPTED"),
            make_tdd_record(invoice_number="INV-003", submission_status="REJECTED"),
        ],
    )
    if report.total_invoices != 3: raise Exception(f"Total: {report.total_invoices}")
    if report.total_accepted != 2: raise Exception(f"Accepted: {report.total_accepted}")
    if report.total_rejected != 1: raise Exception(f"Rejected: {report.total_rejected}")
run_test("TDD report aggregation", t44)

def t45():
    report = TDDReport(
        tenant_trn="100234567890003",
        report_period_from="2026-02-01",
        report_period_to="2026-02-28",
        records=[make_tdd_record(total_amount=Decimal("10500"), total_vat=Decimal("500"))] * 5,
    )
    if report.total_value != Decimal("52500"): raise Exception(f"Value: {report.total_value}")
    if report.total_vat != Decimal("2500"): raise Exception(f"VAT: {report.total_vat}")
run_test("TDD total value/vat", t45)

def t46():
    report = TDDReport(
        tenant_trn="100234567890003",
        report_period_from="2026-02-01",
        report_period_to="2026-02-28",
        records=[
            make_tdd_record(submission_status="ACCEPTED"),
            make_tdd_record(submission_status="ACCEPTED"),
            make_tdd_record(submission_status="REJECTED"),
            make_tdd_record(submission_status="ACCEPTED"),
        ],
    )
    if report.compliance_rate != 75.0: raise Exception(f"Rate: {report.compliance_rate}")
run_test("compliance rate 75%", t46)

def t47():
    report = TDDReport(tenant_trn="100234567890003",
                       report_period_from="2026-01-01", report_period_to="2026-01-31",
                       records=[])
    if report.compliance_rate != 100.0: raise Exception(f"Empty rate: {report.compliance_rate}")
run_test("empty report 100% compliance", t47)

def t48():
    report = TDDReport(tenant_trn="100234567890003",
                       report_period_from="2026-02-01", report_period_to="2026-02-28",
                       records=[make_tdd_record(), make_tdd_record()])
    s = report.summary()
    if "tenant_trn" not in s: raise Exception("Missing tenant_trn")
    if "compliance_rate" not in s: raise Exception("Missing compliance_rate")
    if s["total_invoices"] != 2: raise Exception(f"Total: {s['total_invoices']}")
run_test("summary dict", t48)

def t49():
    report = TDDReport(tenant_trn="100234567890003",
                       report_period_from="2026-02-01", report_period_to="2026-02-28",
                       records=[make_tdd_record(), make_tdd_record()])
    rows = report.to_csv_rows()
    if len(rows) != 3: raise Exception(f"Expected 3 rows (header + 2), got {len(rows)}")
    if rows[0][0] != "Invoice Number": raise Exception(f"Header: {rows[0][0]}")
    if rows[1][0] != "INV-001": raise Exception(f"Data: {rows[1][0]}")
run_test("CSV export rows", t49)

def t50():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    record = build_tdd_record(req, outcome)
    if record.invoice_number != req.invoice_number: raise Exception("Number mismatch")
    if record.submission_status != "ACCEPTED": raise Exception(f"Status: {record.submission_status}")
run_test("build_tdd_record from outcome", t50)


# ============================================================
# 8. STATE MACHINE INTEGRATION (6 tests)
# ============================================================
print("\n=== STATE INTEGRATION (6 tests) ===")

def t51():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    if outcome.new_invoice_state != "ACCEPTED": raise Exception(f"State: {outcome.new_invoice_state}")
    if outcome.trigger != "asp_accepted": raise Exception(f"Trigger: {outcome.trigger}")
run_test("sandbox -> ACCEPTED + trigger", t51)

def t52():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.PEPPOL_AE)
    if outcome.new_invoice_state != "SUBMITTED": raise Exception(f"State: {outcome.new_invoice_state}")
    if outcome.trigger != "asp_submitted": raise Exception(f"Trigger: {outcome.trigger}")
run_test("peppol dry -> SUBMITTED + trigger", t52)

def t53():
    fail_transport = SandboxTransport(fail_rate=1.0)
    req = make_request()
    outcome = submit_invoice(req, transport=fail_transport,
                             config=ASPConfig(provider=ASPProvider.SANDBOX, base_url="", max_retries=1))
    if outcome.new_invoice_state != "ERROR": raise Exception(f"State: {outcome.new_invoice_state}")
    if outcome.trigger != "asp_error": raise Exception(f"Trigger: {outcome.trigger}")
run_test("error -> ERROR + trigger", t53)

def t54():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    record = build_asp_submission_record(req, outcome)
    if "invoice_id" not in record: raise Exception("Missing invoice_id")
    if "asp_status" not in record: raise Exception("Missing asp_status")
    if "peppol_message_id" not in record: raise Exception("Missing peppol_message_id")
    if record["asp_status"] != "ACCEPTED": raise Exception(f"Status: {record['asp_status']}")
run_test("ORM record builder", t54)

def t55():
    req = make_request()
    outcome = submit_invoice(req, provider=ASPProvider.SANDBOX)
    record = build_asp_submission_record(req, outcome)
    # Should be valid UUID
    inv_id = record["invoice_id"]
    if not isinstance(inv_id, uuid.UUID): raise Exception(f"Not UUID: {type(inv_id)}")
run_test("ORM record has UUID invoice_id", t55)

def t56():
    # Verify trigger names match Session 07 state machine
    valid_triggers = {"asp_submitted", "asp_accepted", "asp_rejected", "asp_error"}
    for provider in [ASPProvider.SANDBOX, ASPProvider.PEPPOL_AE]:
        req = make_request()
        outcome = submit_invoice(req, provider=provider)
        if outcome.trigger not in valid_triggers:
            raise Exception(f"Invalid trigger '{outcome.trigger}' for {provider}")
run_test("triggers match S07 state machine", t56)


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
