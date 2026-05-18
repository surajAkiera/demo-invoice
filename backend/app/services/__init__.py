"""
Aarama E-Invoicing Services
Integrates: Validation Engine v2.1, UBL Generator, QR/Crypto Stamp, ASP Submission
"""
# v2.1 validation engine (140+ rules, self-billing, code lists)
from app.services.validation_engine_v2 import (
    validate_invoice, run_validation, InvoiceData, LineData,
    ValidationReport, ValidationOutcome, RuleResult,
    can_transition, get_trigger, get_allowed_transitions, is_terminal,
    STATE_TRANSITIONS, InvoiceState, PINTAEValidator,
    VALID_DOC_TYPES, VALID_CURRENCIES, VALID_UOM_CODES, VALID_COUNTRY_CODES,
)
# v2 validation service (FastAPI bridge)
from app.services.validation_service import validate_and_transition
from app.services.ubl_generator import (
    generate_ubl, generate_xml_hash, validate_ubl_structure,
    generate_ubl_from_orm, UBLInvoiceData, UBLLineData, PartyData,
)
from app.services.qr_stamp import (
    stamp_invoice, stamp_invoice_from_orm, InvoiceSigner,
    QRPayload, StampResult, generate_qr_matrix, matrix_to_svg,
)
from app.services.asp_submission import (
    submit_invoice as asp_submit_invoice,
    SubmissionRequest, SubmissionResponse, SubmissionOutcome,
    ASPProvider, SandboxTransport, PeppolTransport,
    parse_webhook, webhook_to_state_transition,
    TDDReport, TDDRecord, build_tdd_record,
    build_asp_submission_record,
)
from app.services.ai_exception_resolver import (
    analyze_exceptions, analyze_exceptions_async,
    apply_auto_fixes, build_exception_update,
    build_context_from_orm,
    analyze_batch, analyze_batch_async,
    InvoiceContext, FailedRule, Resolution, ExceptionAnalysis,
    ResolutionAction, Confidence,
)
from app.services.llm_provider import (
    ResilientLLMClient, LLMConfig, LLMResponse, ProviderName,
    GroqProvider, AnthropicProvider,
    get_llm_client, reset_llm_client,
)