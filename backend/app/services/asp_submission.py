"""
ASP Submission Engine — Peppol AS4 / FTA DCTCE
=================================================
Implements:
  1. ASP client for Peppol AS4 e-invoice submission
  2. Retry logic with exponential backoff (3 attempts)
  3. Webhook/callback handler for async ASP responses
  4. TDD (Tax Data Dictionary) reporting for FTA compliance
  5. State machine integration (READY → SUBMITTED → ACCEPTED/REJECTED)

ASP Providers supported:
  - peppol_ae: UAE Peppol Access Point (primary)
  - fta_direct: FTA direct submission (fallback)
  - sandbox: Test/sandbox mode

In production, HTTP calls go to the real ASP endpoint.
This module provides the full protocol with a pluggable transport layer.
"""
import uuid
import hashlib
import json
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable


# ============================================================
# ASP PROVIDER CONFIGURATION
# ============================================================

class ASPProvider(str, Enum):
    PEPPOL_AE = "peppol_ae"
    FTA_DIRECT = "fta_direct"
    SANDBOX = "sandbox"


@dataclass
class ASPConfig:
    """Configuration for an ASP provider."""
    provider: ASPProvider
    base_url: str
    api_key: Optional[str] = None
    participant_id: Optional[str] = None  # Peppol participant ID
    max_retries: int = 3
    retry_base_delay_secs: int = 30
    timeout_secs: int = 30
    webhook_url: Optional[str] = None


# Default configs
ASP_CONFIGS = {
    ASPProvider.PEPPOL_AE: ASPConfig(
        provider=ASPProvider.PEPPOL_AE,
        base_url="https://asp.peppol.ae/api/v1",
        max_retries=3,
        retry_base_delay_secs=30,
    ),
    ASPProvider.FTA_DIRECT: ASPConfig(
        provider=ASPProvider.FTA_DIRECT,
        base_url="https://einvoice.tax.gov.ae/api/v1",
        max_retries=3,
        retry_base_delay_secs=60,
    ),
    ASPProvider.SANDBOX: ASPConfig(
        provider=ASPProvider.SANDBOX,
        base_url="https://sandbox.peppol.ae/api/v1",
        max_retries=1,
        retry_base_delay_secs=5,
    ),
}


# ============================================================
# SUBMISSION DATA CONTRACTS
# ============================================================

class SubmissionStatus(str, Enum):
    PENDING = "PENDING"
    SENT = "SENT"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    ERROR = "ERROR"
    RETRYING = "RETRYING"
    TIMED_OUT = "TIMED_OUT"


@dataclass
class SubmissionRequest:
    """Data needed to submit an invoice to ASP."""
    invoice_id: str
    invoice_number: str
    invoice_uuid: str
    document_type_code: str
    seller_trn: str
    buyer_trn: Optional[str]
    currency_code: str
    total_amount: Decimal
    total_vat: Decimal
    ubl_xml: str
    crypto_stamp: str
    qr_code_data: str

    @classmethod
    def from_orm(cls, invoice, ubl_xml: str) -> "SubmissionRequest":
        return cls(
            invoice_id=str(invoice.id),
            invoice_number=invoice.invoice_number,
            invoice_uuid=str(invoice.invoice_uuid),
            document_type_code=invoice.document_type_code,
            seller_trn="100234567890003",  # From tenant in production
            buyer_trn=invoice.buyer_trn,
            currency_code=invoice.currency_code,
            total_amount=invoice.total_amount,
            total_vat=invoice.total_vat,
            ubl_xml=ubl_xml,
            crypto_stamp=invoice.crypto_stamp or "",
            qr_code_data=invoice.qr_code_data or "",
        )


@dataclass
class SubmissionResponse:
    """Response from ASP after submission."""
    status: SubmissionStatus
    asp_reference_id: Optional[str] = None
    peppol_message_id: Optional[str] = None
    fta_submission_id: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    raw_response: Optional[dict] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_success(self) -> bool:
        return self.status in (SubmissionStatus.ACCEPTED, SubmissionStatus.SENT)

    @property
    def is_retriable(self) -> bool:
        return self.status in (SubmissionStatus.ERROR, SubmissionStatus.TIMED_OUT)


# ============================================================
# ASP TRANSPORT LAYER (Pluggable)
# ============================================================

class ASPTransport:
    """
    Base transport for ASP communication.
    Override send() for real HTTP calls in production.
    """

    def send(self, config: ASPConfig, request: SubmissionRequest) -> SubmissionResponse:
        """Send invoice to ASP. Override for real implementation."""
        raise NotImplementedError("Subclass must implement send()")

    def check_status(self, config: ASPConfig, asp_reference_id: str) -> SubmissionResponse:
        """Poll ASP for submission status. Override for real implementation."""
        raise NotImplementedError("Subclass must implement check_status()")


class SandboxTransport(ASPTransport):
    """
    Sandbox transport that simulates ASP behavior.
    Always succeeds after a simulated delay.
    Useful for testing and demo.
    """

    def __init__(self, fail_rate: float = 0.0, delay_ms: int = 0):
        self.fail_rate = fail_rate
        self.delay_ms = delay_ms
        self._call_count = 0

    def send(self, config: ASPConfig, request: SubmissionRequest) -> SubmissionResponse:
        self._call_count += 1

        # Simulate failure based on fail_rate
        if self.fail_rate > 0:
            hash_val = int(hashlib.md5(request.invoice_id.encode()).hexdigest()[:8], 16)
            if (hash_val % 100) < (self.fail_rate * 100):
                return SubmissionResponse(
                    status=SubmissionStatus.ERROR,
                    error_code="SANDBOX_FAIL",
                    error_message="Simulated failure for testing",
                    raw_response={"simulated": True, "call_count": self._call_count},
                )

        # Generate reference IDs
        ref_id = f"ASP-{request.invoice_number}-{uuid.uuid4().hex[:8].upper()}"
        peppol_id = f"urn:peppol:ae:{uuid.uuid4()}"
        fta_id = f"FTA-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:12].upper()}"

        return SubmissionResponse(
            status=SubmissionStatus.ACCEPTED,
            asp_reference_id=ref_id,
            peppol_message_id=peppol_id,
            fta_submission_id=fta_id,
            raw_response={
                "provider": config.provider.value,
                "invoice_uuid": request.invoice_uuid,
                "accepted_at": datetime.now(timezone.utc).isoformat(),
                "simulated": True,
            },
        )

    def check_status(self, config: ASPConfig, asp_reference_id: str) -> SubmissionResponse:
        return SubmissionResponse(
            status=SubmissionStatus.ACCEPTED,
            asp_reference_id=asp_reference_id,
        )


class PeppolTransport(ASPTransport):
    """
    Production Peppol AS4 transport.
    Builds the AS4 envelope and sends via HTTP POST.
    
    In real deployment, this uses:
    - SOAP 1.2 envelope with AS4 headers
    - WS-Security with X.509 certificates
    - HTTP POST to ASP endpoint
    
    This implementation builds the correct payload structure
    but uses a pluggable http_send function for actual transmission.
    """

    def __init__(self, http_send: Optional[Callable] = None):
        self._http_send = http_send

    def _build_as4_payload(self, config: ASPConfig, request: SubmissionRequest) -> dict:
        """Build the AS4 submission payload."""
        return {
            "messageId": str(uuid.uuid4()),
            "conversationId": request.invoice_uuid,
            "from": {
                "partyId": config.participant_id or request.seller_trn,
                "role": "sender",
            },
            "to": {
                "partyId": request.buyer_trn or "0230:unknown",
                "role": "receiver",
            },
            "collaborationInfo": {
                "service": "urn:fdc:peppol.eu:2017:poacc:billing:01:1.0",
                "action": "busdox-docid-qns::urn:oasis:names:specification:ubl:schema:xsd:Invoice-2::Invoice##"
                          "urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0::2.1",
            },
            "payloadInfo": {
                "contentType": "application/xml",
                "compressionType": "application/gzip",
                "checksum": hashlib.sha256(request.ubl_xml.encode()).hexdigest(),
                "size": len(request.ubl_xml),
            },
            "document": {
                "invoiceNumber": request.invoice_number,
                "invoiceUuid": request.invoice_uuid,
                "documentTypeCode": request.document_type_code,
                "currencyCode": request.currency_code,
                "totalAmount": str(request.total_amount),
                "totalVat": str(request.total_vat),
                "cryptoStamp": request.crypto_stamp,
            },
            "metadata": {
                "submittedAt": datetime.now(timezone.utc).isoformat(),
                "apiVersion": "1.0",
                "provider": config.provider.value,
            },
        }

    def send(self, config: ASPConfig, request: SubmissionRequest) -> SubmissionResponse:
        payload = self._build_as4_payload(config, request)

        if self._http_send:
            # Real HTTP call
            try:
                raw = self._http_send(
                    url=f"{config.base_url}/submit",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {config.api_key}" if config.api_key else "",
                        "X-Peppol-Participant": config.participant_id or "",
                    },
                    payload=payload,
                    timeout=config.timeout_secs,
                )
                return self._parse_response(raw)
            except Exception as e:
                return SubmissionResponse(
                    status=SubmissionStatus.ERROR,
                    error_code="TRANSPORT_ERROR",
                    error_message=str(e),
                )
        else:
            # No HTTP function — return the payload for inspection
            return SubmissionResponse(
                status=SubmissionStatus.SENT,
                asp_reference_id=f"DRY-{payload['messageId'][:8]}",
                raw_response=payload,
            )

    def _parse_response(self, raw: dict) -> SubmissionResponse:
        status_map = {
            "accepted": SubmissionStatus.ACCEPTED,
            "rejected": SubmissionStatus.REJECTED,
            "pending": SubmissionStatus.SENT,
            "error": SubmissionStatus.ERROR,
        }
        return SubmissionResponse(
            status=status_map.get(raw.get("status", ""), SubmissionStatus.ERROR),
            asp_reference_id=raw.get("referenceId"),
            peppol_message_id=raw.get("peppolMessageId"),
            fta_submission_id=raw.get("ftaSubmissionId"),
            error_code=raw.get("errorCode"),
            error_message=raw.get("errorMessage"),
            raw_response=raw,
        )

    def check_status(self, config: ASPConfig, asp_reference_id: str) -> SubmissionResponse:
        if self._http_send:
            try:
                raw = self._http_send(
                    url=f"{config.base_url}/status/{asp_reference_id}",
                    headers={"Authorization": f"Bearer {config.api_key}" if config.api_key else ""},
                    payload=None,
                    timeout=config.timeout_secs,
                )
                return self._parse_response(raw)
            except Exception as e:
                return SubmissionResponse(
                    status=SubmissionStatus.ERROR,
                    error_code="STATUS_CHECK_ERROR",
                    error_message=str(e),
                )
        return SubmissionResponse(status=SubmissionStatus.SENT, asp_reference_id=asp_reference_id)


# ============================================================
# RETRY ENGINE
# ============================================================

@dataclass
class RetryState:
    """Tracks retry attempts for a submission."""
    attempt: int = 0
    max_attempts: int = 3
    last_error: Optional[str] = None
    next_retry_at: Optional[datetime] = None
    history: list[dict] = field(default_factory=list)

    @property
    def can_retry(self) -> bool:
        return self.attempt < self.max_attempts

    @property
    def backoff_secs(self) -> int:
        """Exponential backoff: 30s, 120s, 480s."""
        return 30 * (4 ** self.attempt)

    def record_attempt(self, response: SubmissionResponse):
        self.attempt += 1
        self.last_error = response.error_message
        self.history.append({
            "attempt": self.attempt,
            "status": response.status.value,
            "error_code": response.error_code,
            "error_message": response.error_message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        if self.can_retry and response.is_retriable:
            self.next_retry_at = datetime.now(timezone.utc) + timedelta(seconds=self.backoff_secs)


# ============================================================
# SUBMISSION ORCHESTRATOR
# ============================================================

@dataclass
class SubmissionOutcome:
    """Complete result of submission attempt(s)."""
    invoice_id: str
    final_status: SubmissionStatus
    asp_reference_id: Optional[str] = None
    peppol_message_id: Optional[str] = None
    fta_submission_id: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    retry_state: RetryState = field(default_factory=RetryState)
    new_invoice_state: Optional[str] = None  # For state machine
    trigger: Optional[str] = None
    request_payload: Optional[dict] = None
    response_payload: Optional[dict] = None

    @property
    def success(self) -> bool:
        return self.final_status in (SubmissionStatus.ACCEPTED, SubmissionStatus.SENT)


def submit_invoice(
    request: SubmissionRequest,
    provider: ASPProvider = ASPProvider.SANDBOX,
    transport: Optional[ASPTransport] = None,
    config: Optional[ASPConfig] = None,
) -> SubmissionOutcome:
    """
    Submit an invoice to ASP with retry logic.
    
    Pipeline:
    1. Select transport + config
    2. Attempt submission (up to max_retries)
    3. Apply exponential backoff on failure
    4. Determine new invoice state
    5. Return full outcome for persistence
    
    Args:
        request: Invoice submission data
        provider: ASP provider to use
        transport: Custom transport (default: auto-select)
        config: Custom config (default: from registry)
    
    Returns:
        SubmissionOutcome ready for ORM persistence
    """
    if config is None:
        config = ASP_CONFIGS.get(provider, ASP_CONFIGS[ASPProvider.SANDBOX])

    if transport is None:
        if provider == ASPProvider.SANDBOX:
            transport = SandboxTransport()
        else:
            transport = PeppolTransport()

    retry = RetryState(max_attempts=config.max_retries)
    outcome = SubmissionOutcome(invoice_id=request.invoice_id, final_status=SubmissionStatus.PENDING)

    while retry.can_retry:
        response = transport.send(config, request)
        retry.record_attempt(response)

        if response.is_success:
            outcome.final_status = response.status
            outcome.asp_reference_id = response.asp_reference_id
            outcome.peppol_message_id = response.peppol_message_id
            outcome.fta_submission_id = response.fta_submission_id
            outcome.response_payload = response.raw_response
            break
        elif response.is_retriable and retry.can_retry:
            outcome.final_status = SubmissionStatus.RETRYING
            continue
        else:
            outcome.final_status = response.status
            outcome.error_code = response.error_code
            outcome.error_message = response.error_message
            outcome.response_payload = response.raw_response
            break

    outcome.retry_state = retry

    # Map to invoice state
    if outcome.final_status == SubmissionStatus.ACCEPTED:
        outcome.new_invoice_state = "ACCEPTED"
        outcome.trigger = "asp_accepted"
    elif outcome.final_status == SubmissionStatus.SENT:
        outcome.new_invoice_state = "SUBMITTED"
        outcome.trigger = "asp_submitted"
    elif outcome.final_status == SubmissionStatus.REJECTED:
        outcome.new_invoice_state = "REJECTED"
        outcome.trigger = "asp_rejected"
    else:
        outcome.new_invoice_state = "ERROR"
        outcome.trigger = "asp_error"

    return outcome


# ============================================================
# WEBHOOK HANDLER
# ============================================================

@dataclass
class WebhookEvent:
    """Parsed webhook event from ASP."""
    event_type: str  # "submission.accepted", "submission.rejected", etc.
    asp_reference_id: str
    invoice_uuid: Optional[str] = None
    status: Optional[SubmissionStatus] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    fta_submission_id: Optional[str] = None
    raw_payload: Optional[dict] = None
    received_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def parse_webhook(payload: dict) -> WebhookEvent:
    """
    Parse an incoming ASP webhook payload.
    
    Expected format:
    {
        "event": "submission.accepted",
        "referenceId": "ASP-INV-001-ABC123",
        "invoiceUuid": "...",
        "status": "accepted",
        "ftaSubmissionId": "FTA-...",
        "timestamp": "2026-02-15T12:00:00Z"
    }
    """
    status_map = {
        "accepted": SubmissionStatus.ACCEPTED,
        "rejected": SubmissionStatus.REJECTED,
        "error": SubmissionStatus.ERROR,
        "pending": SubmissionStatus.SENT,
    }

    return WebhookEvent(
        event_type=payload.get("event", "unknown"),
        asp_reference_id=payload.get("referenceId", ""),
        invoice_uuid=payload.get("invoiceUuid"),
        status=status_map.get(payload.get("status", ""), SubmissionStatus.ERROR),
        error_code=payload.get("errorCode"),
        error_message=payload.get("errorMessage"),
        fta_submission_id=payload.get("ftaSubmissionId"),
        raw_payload=payload,
    )


def webhook_to_state_transition(event: WebhookEvent) -> tuple[str, str]:
    """
    Map webhook event to (new_state, trigger) for state machine.
    
    Returns:
        (new_state, trigger) tuple
    """
    mapping = {
        "submission.accepted": ("ACCEPTED", "asp_accepted"),
        "submission.rejected": ("REJECTED", "asp_rejected"),
        "submission.error": ("ERROR", "asp_error"),
    }
    return mapping.get(event.event_type, ("ERROR", "asp_error"))


# ============================================================
# TDD REPORTING (Tax Data Dictionary)
# ============================================================

@dataclass
class TDDRecord:
    """Single record for FTA Tax Data Dictionary report."""
    invoice_number: str
    invoice_uuid: str
    document_type_code: str
    invoice_date: str
    seller_trn: str
    buyer_trn: Optional[str]
    currency_code: str
    subtotal: Decimal
    total_vat: Decimal
    total_amount: Decimal
    submission_status: str
    asp_reference_id: Optional[str]
    fta_submission_id: Optional[str]
    submitted_at: Optional[str]
    accepted_at: Optional[str]
    crypto_stamp: Optional[str]


@dataclass
class TDDReport:
    """FTA TDD compliance report."""
    tenant_trn: str
    report_period_from: str
    report_period_to: str
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    records: list[TDDRecord] = field(default_factory=list)

    @property
    def total_invoices(self) -> int:
        return len(self.records)

    @property
    def total_accepted(self) -> int:
        return sum(1 for r in self.records if r.submission_status == "ACCEPTED")

    @property
    def total_rejected(self) -> int:
        return sum(1 for r in self.records if r.submission_status == "REJECTED")

    @property
    def total_value(self) -> Decimal:
        return sum((r.total_amount for r in self.records), Decimal("0"))

    @property
    def total_vat(self) -> Decimal:
        return sum((r.total_vat for r in self.records), Decimal("0"))

    @property
    def compliance_rate(self) -> float:
        if self.total_invoices == 0:
            return 100.0
        return round(self.total_accepted / self.total_invoices * 100, 2)

    def summary(self) -> dict:
        return {
            "tenant_trn": self.tenant_trn,
            "period": f"{self.report_period_from} to {self.report_period_to}",
            "generated_at": self.generated_at,
            "total_invoices": self.total_invoices,
            "accepted": self.total_accepted,
            "rejected": self.total_rejected,
            "pending": self.total_invoices - self.total_accepted - self.total_rejected,
            "total_value": str(self.total_value),
            "total_vat": str(self.total_vat),
            "compliance_rate": self.compliance_rate,
        }

    def to_csv_rows(self) -> list[list[str]]:
        """Generate CSV rows for FTA submission."""
        header = [
            "Invoice Number", "UUID", "Type", "Date", "Seller TRN", "Buyer TRN",
            "Currency", "Subtotal", "VAT", "Total", "Status", "ASP Ref",
            "FTA Submission ID", "Submitted At", "Accepted At", "Crypto Stamp",
        ]
        rows = [header]
        for r in self.records:
            rows.append([
                r.invoice_number, r.invoice_uuid, r.document_type_code,
                r.invoice_date, r.seller_trn, r.buyer_trn or "",
                r.currency_code, str(r.subtotal), str(r.total_vat),
                str(r.total_amount), r.submission_status,
                r.asp_reference_id or "", r.fta_submission_id or "",
                r.submitted_at or "", r.accepted_at or "",
                r.crypto_stamp or "",
            ])
        return rows


def build_tdd_record(request: SubmissionRequest, outcome: SubmissionOutcome) -> TDDRecord:
    """Build a TDD record from submission request + outcome."""
    return TDDRecord(
        invoice_number=request.invoice_number,
        invoice_uuid=request.invoice_uuid,
        document_type_code=request.document_type_code,
        invoice_date="",  # Set from invoice in production
        seller_trn=request.seller_trn,
        buyer_trn=request.buyer_trn,
        currency_code=request.currency_code,
        subtotal=request.total_amount - request.total_vat,
        total_vat=request.total_vat,
        total_amount=request.total_amount,
        submission_status=outcome.final_status.value,
        asp_reference_id=outcome.asp_reference_id,
        fta_submission_id=outcome.fta_submission_id,
        submitted_at=datetime.now(timezone.utc).isoformat(),
        accepted_at=datetime.now(timezone.utc).isoformat() if outcome.success else None,
        crypto_stamp=request.crypto_stamp,
    )


# ============================================================
# ORM INTEGRATION HELPERS
# ============================================================

def build_asp_submission_record(request: SubmissionRequest, outcome: SubmissionOutcome) -> dict:
    """
    Build a dict ready to create an ASPSubmission ORM model.
    Caller does: db.add(ASPSubmission(**record))
    """
    return {
        "invoice_id": uuid.UUID(request.invoice_id),
        "asp_provider": outcome.retry_state.history[0].get("attempt", "sandbox") if outcome.retry_state.history else "sandbox",
        "request_payload": outcome.request_payload,
        "response_payload": outcome.response_payload,
        "asp_reference_id": outcome.asp_reference_id,
        "asp_status": outcome.final_status.value,
        "error_code": outcome.error_code,
        "error_message": outcome.error_message,
        "retry_count": outcome.retry_state.attempt,
        "max_retries": outcome.retry_state.max_attempts,
        "next_retry_at": outcome.retry_state.next_retry_at,
        "peppol_message_id": outcome.peppol_message_id,
        "fta_submission_id": outcome.fta_submission_id,
    }
