"""
Aarama E-Invoicing Platform — Pydantic v2 Schemas
Request/Response types for all API endpoints
"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict


# ============================================================
# SHARED
# ============================================================
class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class PaginatedResponse(BaseModel):
    items: list = []
    total: int = 0
    page: int = 1
    page_size: int = 20
    pages: int = 0


# ============================================================
# INVOICE LINE
# ============================================================
class InvoiceLineCreate(BaseModel):
    description: str
    item_code: str | None = None
    unit_code: str = "EA"
    quantity: Decimal = Decimal("1")
    unit_price: Decimal
    vat_category: str = "S"
    vat_rate: Decimal = Decimal("5.00")
    discount_amount: Decimal = Decimal("0")
    discount_reason: str | None = None


class InvoiceLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    line_number: int
    description: str
    item_code: str | None
    unit_code: str
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal
    vat_category: str
    vat_rate: Decimal
    vat_amount: Decimal
    discount_amount: Decimal


# ============================================================
# INVOICE
# ============================================================
class InvoiceCreate(BaseModel):
    invoice_number: str
    vendor_id: uuid.UUID | None = None
    document_type_code: str = "380"
    invoice_date: date
    due_date: date | None = None
    currency_code: str = "AED"
    buyer_name: str | None = None
    buyer_trn: str | None = None
    source_type: str = "api"
    lines: list[InvoiceLineCreate] = []


class InvoiceListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    invoice_number: str
    invoice_uuid: uuid.UUID
    document_type_code: str
    invoice_date: date
    currency_code: str
    subtotal: Decimal
    total_vat: Decimal
    total_amount: Decimal
    state: str
    source_type: str
    vendor_name: str | None = None
    buyer_name: str | None = None
    created_at: datetime


class ValidationResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    rule_id: str
    rule_category: str
    passed: bool
    severity: str
    error_code: str | None
    error_message: str | None
    field_path: str | None
    validated_at: datetime


class StateHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    from_state: str | None
    to_state: str
    trigger: str
    actor_type: str
    created_at: datetime


class InvoiceDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    invoice_number: str
    invoice_uuid: uuid.UUID
    document_type_code: str
    invoice_date: date
    due_date: date | None
    currency_code: str
    subtotal: Decimal
    total_vat: Decimal
    total_amount: Decimal
    buyer_name: str | None
    buyer_trn: str | None
    state: str
    source_type: str
    ocr_confidence: Decimal | None
    qr_code_data: str | None
    crypto_stamp: str | None
    processing_started_at: datetime | None
    processing_completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    vendor_name: str | None = None
    lines: list[InvoiceLineResponse] = []
    validation_results: list[ValidationResultResponse] = []
    state_history: list[StateHistoryResponse] = []


# ============================================================
# VENDOR
# ============================================================
class VendorCreate(BaseModel):
    name: str
    trade_name: str | None = None
    trn: str | None = None
    email: str | None = None
    phone: str | None = None
    contact_person: str | None = None
    address_line1: str | None = None
    city: str | None = None
    country_code: str = "AE"


class VendorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    trade_name: str | None
    trn: str | None
    email: str | None
    phone: str | None
    contact_person: str | None
    city: str | None
    country_code: str
    performance_score: Decimal
    total_invoices: int
    total_exceptions: int
    avg_processing_secs: Decimal
    is_active: bool
    created_at: datetime


# ============================================================
# EXCEPTION
# ============================================================
class ExceptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    invoice_id: uuid.UUID
    exception_type: str
    agent_action: str
    agent_attempts: int
    confidence_score: Decimal | None
    priority: str
    status: str
    reviewer_notes: str | None
    opened_at: datetime
    resolved_at: datetime | None
    invoice_number: str | None = None
    vendor_name: str | None = None
    total_amount: Decimal | None = None


class ExceptionResolve(BaseModel):
    action: str = Field(..., pattern="^(APPROVE|REJECT|ESCALATE)$")
    notes: str | None = None


# ============================================================
# AUDIT LOG
# ============================================================
class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    action: str
    actor_type: str
    actor_label: str | None
    diff: dict | None
    created_at: datetime


# ============================================================
# DASHBOARD
# ============================================================
class DashboardKPI(BaseModel):
    total_invoices: int = 0
    accepted: int = 0
    exceptions: int = 0
    rejected: int = 0
    pass_rate: float = 0.0
    avg_processing_secs: float = 0.0
    total_value: Decimal = Decimal("0")
    pending_penalty_aed: Decimal = Decimal("0")


class DashboardSummary(BaseModel):
    kpis: DashboardKPI
    invoices_by_state: dict[str, int] = {}
    daily_volume: list[dict] = []
    top_failed_rules: list[dict] = []
    recent_activity: list[dict] = []


# ============================================================
# ANALYTICS
# ============================================================
class AnalyticsSummary(BaseModel):
    status_distribution: dict[str, int] = {}
    top_vendors: list[dict] = []
    processing_time_distribution: list[dict] = []
    exception_trend: list[dict] = []
    vat_summary: dict = {}


# ============================================================
# BULK UPLOAD
# ============================================================
class BulkUploadResult(BaseModel):
    total_rows: int = 0
    valid: int = 0
    errors: int = 0
    warnings: int = 0
    invoices_created: list[uuid.UUID] = []
    row_errors: list[dict] = []


# ============================================================
# REPORTS
# ============================================================
class ReportRequest(BaseModel):
    report_type: str = Field(..., pattern="^(exception_summary|audit_trail|fta_compliance|vendor_readiness|penalty_exposure|invoice_register)$")
    date_from: date | None = None
    date_to: date | None = None
    format: str = "csv"


# ============================================================
# SANDBOX VALIDATION (Public API — no DB required)
# ============================================================
class SandboxAddress(BaseModel):
    """Postal address for seller or buyer."""
    line1: str = Field(..., description="Street address line 1")
    line2: str | None = Field(None, description="Street address line 2")
    city: str = Field(..., description="City name")
    subdivision: str | None = Field(None, description="Emirate code (DXB, AUH, SHJ, AJM, UAQ, RAK, FUJ)")
    country_code: str = Field("AE", description="ISO 3166-1 alpha-2 country code")
    postal_code: str | None = None


class SandboxLineVAT(BaseModel):
    """VAT info for a single invoice line."""
    vat_category_code: str = Field("S", description="VAT category: S, Z, E, O, AE, AA")
    vat_rate: Decimal = Field(Decimal("5"), description="VAT rate percentage")
    vat_amount: Decimal | None = Field(None, description="Calculated VAT amount (optional)")
    exemption_reason: str | None = None
    exemption_reason_code: str | None = None


class SandboxPrice(BaseModel):
    """Price details for a line item."""
    net_price: Decimal = Field(..., description="Net unit price (after allowances)")
    base_quantity: Decimal = Field(Decimal("1"), description="Price base quantity")
    gross_price: Decimal | None = Field(None, description="Gross price before discount")
    discount_amount: Decimal | None = None


class SandboxItem(BaseModel):
    """Item identification."""
    name: str = Field(..., description="Item name")
    description: str | None = None
    seller_item_id: str | None = None
    buyer_item_id: str | None = None
    standard_item_id: str | None = None
    standard_item_scheme: str | None = None
    commodity_classification: str | None = None
    commodity_scheme: str | None = None


class SandboxLine(BaseModel):
    """Single invoice line."""
    line_id: str = Field(..., description="Line identifier (e.g. '1', '2')")
    quantity: Decimal = Field(..., description="Invoiced quantity")
    quantity_uom: str = Field("EA", description="UNECE Rec.20 unit of measure code")
    line_net_amount: Decimal = Field(..., description="Line net amount = quantity × net_price")
    item: SandboxItem
    price: SandboxPrice
    vat_info: SandboxLineVAT = Field(default_factory=SandboxLineVAT)
    note: str | None = None
    period_start: str | None = Field(None, description="YYYY-MM-DD")
    period_end: str | None = Field(None, description="YYYY-MM-DD")
    allowance_amount: Decimal | None = None
    allowance_reason: str | None = None
    charge_amount: Decimal | None = None
    charge_reason: str | None = None


class SandboxValidationRequest(BaseModel):
    """
    Full invoice payload for sandbox validation.
    Supports: 380 (invoice), 381 (credit note), 383 (debit note),
    389 (self-billing), 81 (out-of-scope).
    """
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "invoice_number": "INV-2026-001",
            "issue_date": "2026-02-23",
            "type_code": "380",
            "currency_code": "AED",
            "seller_name": "Aarama Ventures LLP",
            "seller_vat_id": "100234567890003",
            "seller_address": {"line1": "Office 301, Al Quoz", "city": "Dubai", "subdivision": "DXB", "country_code": "AE"},
            "buyer_name": "Acme Trading LLC",
            "buyer_vat_id": "100987654321003",
            "buyer_address": {"line1": "Tower A, Khalifa City", "city": "Abu Dhabi", "subdivision": "AUH", "country_code": "AE"},
            "due_date": "2026-03-25",
            "payment_means_code": "30",
            "sum_line_net": "1000.00",
            "total_vat": "50.00",
            "total_excl_vat": "1000.00",
            "total_incl_vat": "1050.00",
            "amount_due": "1050.00",
            "lines": [{
                "line_id": "1",
                "quantity": "10",
                "quantity_uom": "EA",
                "line_net_amount": "1000.00",
                "item": {"name": "Cloud Hosting Service", "description": "Monthly hosting"},
                "price": {"net_price": "100.00"},
                "vat_info": {"vat_category_code": "S", "vat_rate": "5"},
            }],
        }
    })

    # Required header
    invoice_number: str = Field(..., description="Business invoice number")
    issue_date: date = Field(..., description="Invoice issue date (YYYY-MM-DD)")
    type_code: str = Field("380", description="Document type: 380, 381, 383, 389, 81")
    currency_code: str = Field("AED", description="ISO 4217 currency code")

    # Seller
    seller_name: str = Field(..., description="Seller legal name")
    seller_vat_id: str | None = Field(None, description="Seller TRN (15-digit UAE format)")
    seller_legal_id: str | None = None
    seller_endpoint: str | None = None
    seller_endpoint_scheme: str | None = Field(None, description="EAS code (e.g. '0235')")
    seller_address: SandboxAddress | None = None

    # Buyer
    buyer_name: str = Field(..., description="Buyer legal name")
    buyer_vat_id: str | None = Field(None, description="Buyer TRN")
    buyer_legal_id: str | None = None
    buyer_endpoint: str | None = None
    buyer_endpoint_scheme: str | None = None
    buyer_address: SandboxAddress | None = None

    # Amounts
    sum_line_net: Decimal = Field(..., description="Sum of all line net amounts")
    total_vat: Decimal = Field(Decimal("0"), description="Total VAT amount")
    total_excl_vat: Decimal = Field(..., description="Total excluding VAT")
    total_incl_vat: Decimal = Field(..., description="Total including VAT")
    amount_due: Decimal | None = Field(None, description="Amount due for payment")
    prepaid_amount: Decimal | None = None

    # Optional
    due_date: date | None = None
    payment_means_code: str | None = None
    payment_id: str | None = None
    note: str | None = None
    tax_point_date: date | None = None
    tax_currency_code: str | None = None
    tax_currency_amount: Decimal | None = None
    exchange_rate: Decimal | None = None
    buyer_reference: str | None = None
    order_reference: str | None = None
    contract_reference: str | None = None
    preceding_invoice_ref: str | None = None

    # UAE-specific
    transaction_type: str | None = Field(None, description="UAE transaction code (e.g. '0101')")
    ftz_beneficiary: str | None = None
    disclosed_agent: str | None = None
    summary_period_start: str | None = None
    summary_period_end: str | None = None

    # Lines
    lines: list[SandboxLine] = Field(..., min_length=1, description="Invoice line items (min 1)")


class SandboxRuleResult(BaseModel):
    """Single rule evaluation result."""
    rule_id: str
    rule_name: str
    rule_category: str
    severity: str
    passed: bool
    error_message: str | None = None
    field_path: str | None = None


class SandboxValidationResponse(BaseModel):
    """Response from sandbox validation endpoint."""
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "invoice_id": "INV-2026-001",
            "passed": True,
            "total_rules": 62,
            "rules_passed": 62,
            "rules_failed": 0,
            "engine_version": "2.1.0",
            "failures": [],
            "warnings": [],
            "summary": {
                "PINT_SHARED": {"total": 28, "passed": 28, "failed": 0},
                "PINT_AE_JURISDICTION": {"total": 18, "passed": 18, "failed": 0},
                "ALIGNED_VAT": {"total": 8, "passed": 8, "failed": 0},
                "CODE_LIST": {"total": 8, "passed": 8, "failed": 0},
            },
        }
    })

    invoice_id: str
    passed: bool
    total_rules: int
    rules_passed: int
    rules_failed: int
    engine_version: str
    failures: list[SandboxRuleResult] = []
    warnings: list[SandboxRuleResult] = []
    summary: dict[str, dict] = {}


class BulkValidationRequest(BaseModel):
    """Validate multiple invoices in one call (max 50)."""
    invoices: list[SandboxValidationRequest] = Field(..., min_length=1, max_length=50)


class BulkValidationResponse(BaseModel):
    """Bulk validation results."""
    total: int
    passed: int
    failed: int
    results: list[SandboxValidationResponse]


class EngineInfoResponse(BaseModel):
    """Validation engine capabilities and metadata."""
    engine_version: str
    supported_document_types: dict[str, str]
    supported_currencies: int
    supported_uom_codes: int
    supported_countries: int
    rule_categories: list[str]
    vat_categories: dict[str, str]
    emirate_codes: list[str]
    pint_ae_spec_version: str
    api_version: str
