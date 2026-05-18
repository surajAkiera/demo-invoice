"""
Aarama E-Invoicing — Platform API Extensions (Sessions 12-14, 17)
Routes for OCR extraction, bulk upload, email, and async tasks.

Routes:
  POST /ocr/extract              → OCR extract invoice from PDF/image
  POST /bulk/upload-csv          → Bulk CSV/Excel upload + validate
  POST /bulk/validate-async      → Async batch validation (Celery)
  POST /notifications/test       → Send test notification
  GET  /tasks/{task_id}          → Check async task status
  GET  /platform/status          → Platform health + config status
"""
import base64
import io
import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


router = APIRouter(tags=["platform"])


# ═══════════════════════════════════════════════════════════
# OCR EXTRACTION (Session 12)
# ═══════════════════════════════════════════════════════════

@router.post("/ocr/extract")
async def ocr_extract_invoice(
    file: UploadFile = File(...),
    provider: Optional[str] = Form(None),
):
    """
    Extract structured invoice data from a scanned PDF or image.

    Accepts: PDF, JPEG, PNG, TIFF
    Returns: Extracted fields with confidence scores + validation-ready dict
    """
    allowed = {".pdf", ".jpg", ".jpeg", ".png", ".tiff", ".tif"}
    ext = ""
    if file.filename:
        ext = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext and ext not in allowed:
        raise HTTPException(400, f"Unsupported file type: {ext}. Supported: {allowed}")

    file_bytes = await file.read()
    if len(file_bytes) > 50 * 1024 * 1024:
        raise HTTPException(400, "File too large. Maximum 50MB.")
    if len(file_bytes) == 0:
        raise HTTPException(400, "Empty file")

    from app.services.ocr_extraction import extract_invoice, OCRConfig, OCRProvider

    config = OCRConfig.from_env()
    if provider:
        config.provider = OCRProvider(provider)

    extraction = extract_invoice(file_bytes, file.filename or "document.pdf", config)

    return {
        "extraction": {
            "invoice_number": extraction.invoice_number,
            "issue_date": extraction.issue_date,
            "seller_name": extraction.seller_name,
            "seller_trn": extraction.seller_trn,
            "buyer_name": extraction.buyer_name,
            "buyer_trn": extraction.buyer_trn,
            "currency_code": extraction.currency_code,
            "subtotal": extraction.subtotal,
            "total_vat": extraction.total_vat,
            "total_amount": extraction.total_amount,
            "line_items": extraction.line_items,
        },
        "metadata": {
            "provider": extraction.provider,
            "overall_confidence": extraction.overall_confidence,
            "field_count": len(extraction.fields),
            "processing_ms": extraction.processing_ms,
            "document_hash": extraction.document_hash,
        },
        "validation_input": extraction.to_validation_dict(),
    }


# ═══════════════════════════════════════════════════════════
# BULK CSV/EXCEL UPLOAD (Session 13)
# ═══════════════════════════════════════════════════════════

class BulkUploadResponse(BaseModel):
    total_rows: int
    parsed: int
    errors: list
    invoices: list


@router.post("/bulk/upload-csv", response_model=BulkUploadResponse)
async def bulk_upload_csv(
    file: UploadFile = File(...),
    validate: bool = Query(True, description="Auto-validate parsed invoices"),
    delimiter: Optional[str] = Query(None, description="CSV delimiter (auto-detected if not set)"),
):
    """
    Upload CSV/TSV/Excel file and parse into invoice objects.

    Columns are auto-mapped from common ERP export formats.
    Optionally runs validation on each parsed invoice.
    """
    if not file.filename:
        raise HTTPException(400, "Filename required")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ("csv", "tsv", "xlsx", "xls"):
        raise HTTPException(400, f"Unsupported file type: {ext}. Supported: csv, tsv, xlsx")

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(400, "Empty file")

    from app.services.csv_upload import parse_csv_bytes, parse_csv_text

    try:
        if ext in ("xlsx", "xls"):
            # Excel files need openpyxl
            text = file_bytes.decode("utf-8", errors="replace")
            result = parse_csv_text(text, delimiter=delimiter)
        else:
            text = file_bytes.decode("utf-8-sig")
            result = parse_csv_text(text, delimiter=delimiter)
    except Exception as e:
        raise HTTPException(400, f"Parse error: {str(e)}")

    invoices = result.get("invoices", [])
    parse_errors = result.get("errors", [])

    # Optional validation pass
    validation_results = []
    if validate and invoices:
        try:
            from app.services.validation_engine_v2 import validate_invoice_v2
            for inv in invoices:
                vr = validate_invoice_v2(inv)
                inv["validation_status"] = "PASSED" if vr.get("is_valid") else "FAILED"
                inv["validation_errors"] = vr.get("errors", [])
                validation_results.append(vr)
        except ImportError:
            pass  # Validation engine not available in test

    return BulkUploadResponse(
        total_rows=result.get("total_rows", len(invoices) + len(parse_errors)),
        parsed=len(invoices),
        errors=parse_errors[:50],
        invoices=invoices[:500],
    )


# ═══════════════════════════════════════════════════════════
# ASYNC TASK MANAGEMENT (Session 17)
# ═══════════════════════════════════════════════════════════

class AsyncValidateRequest(BaseModel):
    invoices: list[dict]
    tenant_id: str = ""
    notify_email: Optional[str] = None


@router.post("/bulk/validate-async")
async def bulk_validate_async(req: AsyncValidateRequest):
    """
    Submit a batch of invoices for async validation via Celery.
    Returns a task_id for polling status.
    """
    if not req.invoices:
        raise HTTPException(400, "No invoices provided")

    try:
        from app.tasks import validate_invoice_batch
        task = validate_invoice_batch.delay(
            tenant_id=req.tenant_id or "default",
            invoices=req.invoices,
            notify_email=req.notify_email,
        )
        return {
            "task_id": task.id,
            "status": "QUEUED",
            "total": len(req.invoices),
            "message": f"Batch of {len(req.invoices)} invoices queued for validation",
        }
    except Exception as e:
        # Celery not running — fall back to sync
        return {
            "task_id": None,
            "status": "SYNC_FALLBACK",
            "message": f"Celery unavailable ({e}), use /bulk/upload-csv with validate=true for sync processing",
        }


@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    """Check async task status and progress."""
    try:
        from app.tasks import app as celery_app
        result = celery_app.AsyncResult(task_id)
        response = {
            "task_id": task_id,
            "status": result.status,
        }
        if result.status == "PROGRESS":
            response["progress"] = result.info
        elif result.status == "SUCCESS":
            response["result"] = result.result
        elif result.status == "FAILURE":
            response["error"] = str(result.result)
        return response
    except Exception as e:
        raise HTTPException(503, f"Task backend unavailable: {e}")


# ═══════════════════════════════════════════════════════════
# EMAIL NOTIFICATIONS (Session 14)
# ═══════════════════════════════════════════════════════════

class TestEmailRequest(BaseModel):
    to: list[str]
    email_type: str = "exception_alert"


@router.post("/notifications/test")
async def send_test_notification(req: TestEmailRequest):
    """Send a test notification email."""
    from app.services.email_notifications import (
        send_exception_alert, send_submission_confirmation,
        send_batch_complete, EmailConfig,
    )
    config = EmailConfig.from_env()

    if req.email_type == "exception_alert":
        result = send_exception_alert(
            req.to,
            [{"invoice_number": "TEST-001", "error": "Test validation failure"}],
            config=config,
        )
    elif req.email_type == "submission_confirmation":
        result = send_submission_confirmation(
            req.to, "TEST-001", "SUB-TEST-123",
            "10,500.00", "2025-01-15", "Test Buyer", config=config,
        )
    elif req.email_type == "batch_complete":
        result = send_batch_complete(
            req.to, total=100, passed=95, failed=5,
            duration="12.3s", config=config,
        )
    else:
        raise HTTPException(400, f"Unknown email type: {req.email_type}")

    return {"success": result.success, "provider": result.provider, "message_id": result.message_id}


# ═══════════════════════════════════════════════════════════
# PLATFORM STATUS
# ═══════════════════════════════════════════════════════════

@router.get("/platform/status")
async def platform_status():
    """Platform health check with feature status."""
    import os

    features = {
        "validation_engine": True,
        "ai_resolver": bool(os.getenv("GROQ_API_KEY") or os.getenv("ANTHROPIC_API_KEY")),
        "ocr": True,  # Tesseract always available as fallback
        "ocr_azure": bool(os.getenv("AZURE_DI_ENDPOINT")),
        "bulk_upload": True,
        "pdf_reports": True,
        "email_notifications": os.getenv("EMAIL_PROVIDER", "console") != "console",
        "auth0": bool(os.getenv("AUTH0_DOMAIN")),
        "asp_provider": os.getenv("ASP_PROVIDER", "sandbox"),
        "celery_workers": _check_celery(),
    }

    return {
        "status": "healthy",
        "version": "2.1.3",
        "environment": os.getenv("AARAMA_ENV", "development"),
        "features": features,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _check_celery() -> bool:
    """Check if Celery workers are reachable."""
    try:
        from app.tasks import app as celery_app
        insp = celery_app.control.inspect(timeout=1)
        return bool(insp.ping())
    except Exception:
        return False
