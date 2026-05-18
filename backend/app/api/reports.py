"""
Aarama E-Invoicing — Reports API (Session 15)
Endpoints for generating and downloading FTA compliance reports.

Routes:
  POST /reports/invoice-register      → Generate FTA Invoice Register (PDF/CSV)
  POST /reports/vat-return            → Generate VAT Return Summary (PDF/CSV)
  POST /reports/scorecard             → Generate Compliance Scorecard (PDF)
  POST /reports/exception-aging       → Generate Exception Aging Report (PDF)
  GET  /reports/formats               → List supported export formats

All endpoints accept invoice data in the request body and return
either a streaming PDF download or CSV text. No DB queries — stateless.
"""
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel, Field
from io import BytesIO

from app.services.compliance_reports import (
    generate_invoice_register,
    generate_vat_return,
    generate_scorecard,
    generate_exception_aging,
    register_to_csv,
    vat_return_to_csv,
)
from app.services.pdf_report_generator import (
    register_to_pdf,
    vat_return_to_pdf,
    scorecard_to_pdf,
    aging_to_pdf,
)


router = APIRouter(prefix="/reports", tags=["reports"])


# ═══════════════════════════════════════════════════════════
# REQUEST SCHEMAS
# ═══════════════════════════════════════════════════════════

class ExportFormat(str, Enum):
    PDF = "pdf"
    CSV = "csv"


class VATInfoSchema(BaseModel):
    vat_category_code: str = "S"
    vat_rate: str = "5"


class InvoiceLineSchema(BaseModel):
    line_net_amount: str = "0"
    vat_info: VATInfoSchema = Field(default_factory=VATInfoSchema)


class InvoiceDataSchema(BaseModel):
    """Invoice data for report generation. Matches sandbox/DB export format."""
    invoice_number: str
    issue_date: Optional[str] = None
    invoice_date: Optional[str] = None
    type_code: str = "380"
    currency_code: str = "AED"
    buyer_name: str = ""
    buyer_vat_id: Optional[str] = None
    buyer_trn: Optional[str] = None
    sum_line_net: Optional[str] = None
    total_excl_vat: Optional[str] = None
    subtotal: Optional[str] = None
    total_vat: str = "0"
    total_incl_vat: Optional[str] = None
    total_amount: Optional[str] = None
    state: str = "RECEIVED"
    validation_status: str = "PENDING"
    submission_status: str = "PENDING"
    lines: list[InvoiceLineSchema] = Field(default_factory=list)
    failures: list[dict] = Field(default_factory=list)

    model_config = {"extra": "allow"}


class RegisterRequest(BaseModel):
    invoices: list[InvoiceDataSchema]
    tenant_name: str = ""
    tenant_trn: str = ""
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    format: ExportFormat = ExportFormat.PDF


class VATReturnRequest(BaseModel):
    invoices: list[InvoiceDataSchema]
    tenant_name: str = ""
    tenant_trn: str = ""
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    input_vat: str = "0"
    format: ExportFormat = ExportFormat.PDF


class ScorecardRequest(BaseModel):
    invoices: list[InvoiceDataSchema]
    tenant_name: str = ""
    tenant_trn: str = ""
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    previous_pass_rate: float = 0.0
    format: ExportFormat = ExportFormat.PDF


class ExceptionSchema(BaseModel):
    opened_at: str
    status: str = "OPEN"
    invoice_number: str = ""
    amount: str = "0"
    priority: str = "MEDIUM"

    model_config = {"extra": "allow"}


class AgingRequest(BaseModel):
    exceptions: list[ExceptionSchema]
    reference_date: Optional[str] = None
    tenant_name: str = ""
    format: ExportFormat = ExportFormat.PDF


# ═══════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════

def _parse_date(val: Optional[str]) -> Optional[date]:
    if not val:
        return None
    try:
        return date.fromisoformat(val[:10])
    except (ValueError, TypeError):
        return None


def _stream_pdf(pdf_bytes: bytes, filename: str) -> StreamingResponse:
    """Return PDF as downloadable streaming response."""
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )


def _stream_csv(csv_text: str, filename: str) -> StreamingResponse:
    """Return CSV as downloadable streaming response."""
    csv_bytes = csv_text.encode("utf-8")
    return StreamingResponse(
        BytesIO(csv_bytes),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(csv_bytes)),
        },
    )


# ═══════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════

@router.get("/formats")
async def list_formats():
    """List supported report types and export formats."""
    return {
        "report_types": [
            {
                "id": "invoice-register",
                "name": "FTA Invoice Register",
                "description": "Per Ministerial Decision 243, Article 6",
                "formats": ["pdf", "csv"],
            },
            {
                "id": "vat-return",
                "name": "VAT Return Summary (Form 201)",
                "description": "Per Federal Decree-Law No. 8 of 2017",
                "formats": ["pdf", "csv"],
            },
            {
                "id": "scorecard",
                "name": "Compliance Scorecard",
                "description": "Validation pass rates, penalty exposure",
                "formats": ["pdf"],
            },
            {
                "id": "exception-aging",
                "name": "Exception Aging Report",
                "description": "Open exceptions by age bucket",
                "formats": ["pdf"],
            },
        ],
    }


@router.post("/invoice-register")
async def generate_register_report(req: RegisterRequest):
    """
    Generate FTA Invoice Register.

    Accepts invoice data and returns a PDF or CSV file.
    Per Ministerial Decision No. 243 of 2024, Article 6.
    """
    if not req.invoices:
        raise HTTPException(status_code=400, detail="No invoices provided")

    invoices_dicts = [inv.model_dump() for inv in req.invoices]

    register = generate_invoice_register(
        invoices=invoices_dicts,
        tenant_name=req.tenant_name,
        tenant_trn=req.tenant_trn,
        period_start=_parse_date(req.period_start),
        period_end=_parse_date(req.period_end),
    )

    filename_base = f"fta-register-{req.tenant_trn or 'report'}"

    if req.format == ExportFormat.CSV:
        csv_text = register_to_csv(register)
        return _stream_csv(csv_text, f"{filename_base}.csv")

    pdf_bytes = register_to_pdf(register)
    return _stream_pdf(pdf_bytes, f"{filename_base}.pdf")


@router.post("/vat-return")
async def generate_vat_return_report(req: VATReturnRequest):
    """
    Generate VAT Return Summary (Form 201).

    Maps invoice data to VAT Return Form 201 boxes.
    Per Federal Decree-Law No. 8 of 2017 on Value Added Tax.
    """
    if not req.invoices:
        raise HTTPException(status_code=400, detail="No invoices provided")

    invoices_dicts = [inv.model_dump() for inv in req.invoices]

    summary = generate_vat_return(
        invoices=invoices_dicts,
        tenant_name=req.tenant_name,
        tenant_trn=req.tenant_trn,
        period_start=_parse_date(req.period_start),
        period_end=_parse_date(req.period_end),
        input_vat=Decimal(req.input_vat),
    )

    filename_base = f"vat-return-{req.tenant_trn or 'report'}"

    if req.format == ExportFormat.CSV:
        csv_text = vat_return_to_csv(summary)
        return _stream_csv(csv_text, f"{filename_base}.csv")

    pdf_bytes = vat_return_to_pdf(summary)
    return _stream_pdf(pdf_bytes, f"{filename_base}.pdf")


@router.post("/scorecard")
async def generate_scorecard_report(req: ScorecardRequest):
    """
    Generate Compliance Scorecard.

    Calculates pass rates, penalty exposure, and trend analysis.
    Penalty framework per Cabinet Decision No. 106 of 2024.
    """
    if not req.invoices:
        raise HTTPException(status_code=400, detail="No invoices provided")

    invoices_dicts = [inv.model_dump() for inv in req.invoices]

    scorecard = generate_scorecard(
        invoices=invoices_dicts,
        tenant_name=req.tenant_name,
        tenant_trn=req.tenant_trn,
        period_start=_parse_date(req.period_start),
        period_end=_parse_date(req.period_end),
        previous_pass_rate=req.previous_pass_rate,
    )

    if req.format == ExportFormat.CSV:
        raise HTTPException(
            status_code=400,
            detail="Scorecard is only available in PDF format",
        )

    pdf_bytes = scorecard_to_pdf(scorecard)
    filename = f"scorecard-{req.tenant_trn or 'report'}.pdf"
    return _stream_pdf(pdf_bytes, filename)


@router.post("/exception-aging")
async def generate_aging_report(req: AgingRequest):
    """
    Generate Exception Aging Report.

    Groups open exceptions into age buckets (0-7d, 8-14d, 15-30d, 31-60d, 60+d).
    """
    if not req.exceptions:
        raise HTTPException(status_code=400, detail="No exceptions provided")

    exc_dicts = [e.model_dump() for e in req.exceptions]

    report = generate_exception_aging(
        exceptions=exc_dicts,
        reference_date=_parse_date(req.reference_date),
        tenant_name=req.tenant_name,
    )

    if req.format == ExportFormat.CSV:
        raise HTTPException(
            status_code=400,
            detail="Exception Aging report is only available in PDF format",
        )

    pdf_bytes = aging_to_pdf(report)
    filename = f"exception-aging-{req.tenant_name or 'report'}.pdf"
    return _stream_pdf(pdf_bytes, filename)
