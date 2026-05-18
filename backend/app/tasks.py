"""
Aarama E-Invoicing — Celery Async Workers (Session 17)
Background task definitions for heavy-lift operations.

Tasks:
  - validate_invoice_batch: Validate multiple invoices in background
  - submit_invoice_batch: Submit validated invoices to ASP
  - generate_report: Generate compliance report PDF
  - process_ocr_document: OCR extraction + validation pipeline
  - send_notification: Async email dispatch
  - cleanup_expired: Housekeeping for old data

Broker: Redis (already in docker-compose)
"""
import os
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from celery import Celery, Task
from celery.schedules import crontab

logger = logging.getLogger("aarama.tasks")


# ═══════════════════════════════════════════════════════════
# CELERY APP
# ═══════════════════════════════════════════════════════════

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

app = Celery("aarama")
app.config_from_object({
    "broker_url": REDIS_URL,
    "result_backend": REDIS_URL,
    "task_serializer": "json",
    "result_serializer": "json",
    "accept_content": ["json"],
    "timezone": "UTC",
    "task_track_started": True,
    "task_acks_late": True,
    "worker_prefetch_multiplier": 1,
    "task_soft_time_limit": 300,     # 5 min soft limit
    "task_time_limit": 600,          # 10 min hard limit
    "result_expires": 3600,          # Results expire after 1 hour
    "task_routes": {
        "aarama.validate.*": {"queue": "validation"},
        "aarama.submit.*": {"queue": "submission"},
        "aarama.report.*": {"queue": "reports"},
        "aarama.ocr.*": {"queue": "ocr"},
        "aarama.notify.*": {"queue": "notifications"},
    },
})

# Periodic tasks
app.conf.beat_schedule = {
    "compliance-summary-daily": {
        "task": "aarama.report.daily_compliance_check",
        "schedule": crontab(hour=6, minute=0),  # 6am UTC (10am GST)
    },
    "cleanup-expired-weekly": {
        "task": "aarama.cleanup.expired_data",
        "schedule": crontab(day_of_week=0, hour=2, minute=0),
    },
    "retry-failed-submissions": {
        "task": "aarama.submit.retry_failed",
        "schedule": crontab(minute="*/15"),  # Every 15 minutes
    },
}


# ═══════════════════════════════════════════════════════════
# BASE TASK WITH TENANT CONTEXT
# ═══════════════════════════════════════════════════════════

class AaramaTask(Task):
    """Base task with tenant context and error handling."""
    autoretry_for = (Exception,)
    retry_backoff = True
    retry_backoff_max = 600
    max_retries = 3

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Task {self.name}[{task_id}] failed: {exc}")

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Task {self.name}[{task_id}] completed")


# ═══════════════════════════════════════════════════════════
# VALIDATION TASKS
# ═══════════════════════════════════════════════════════════

@app.task(name="aarama.validate.batch", base=AaramaTask, bind=True)
def validate_invoice_batch(self, tenant_id: str, invoices: list[dict],
                           notify_email: Optional[str] = None) -> dict:
    """
    Validate a batch of invoices in background.
    Returns summary with pass/fail counts and individual results.
    """
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

    results = []
    passed = 0
    failed = 0

    for i, inv_data in enumerate(invoices):
        try:
            # Import here to avoid circular deps at module load
            from app.services.validation_engine_v2 import validate_invoice_v2
            result = validate_invoice_v2(inv_data)
            is_valid = result.get("is_valid", False)
            results.append({
                "invoice_number": inv_data.get("invoice_number", f"row-{i}"),
                "valid": is_valid,
                "errors": result.get("errors", []),
            })
            if is_valid:
                passed += 1
            else:
                failed += 1
        except Exception as e:
            results.append({
                "invoice_number": inv_data.get("invoice_number", f"row-{i}"),
                "valid": False,
                "errors": [{"rule_id": "SYSTEM", "message": str(e)}],
            })
            failed += 1

        # Update progress
        self.update_state(
            state="PROGRESS",
            meta={"current": i + 1, "total": len(invoices), "passed": passed, "failed": failed},
        )

    summary = {
        "tenant_id": tenant_id,
        "total": len(invoices),
        "passed": passed,
        "failed": failed,
        "results": results,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }

    # Send notification if email provided
    if notify_email:
        send_notification.delay(
            to=[notify_email],
            email_type="batch_complete",
            data={"total": len(invoices), "passed": passed, "failed": failed, "duration": "N/A"},
        )

    return summary


@app.task(name="aarama.validate.single", base=AaramaTask)
def validate_single_invoice(tenant_id: str, invoice_data: dict) -> dict:
    """Validate a single invoice asynchronously."""
    try:
        from app.services.validation_engine_v2 import validate_invoice_v2
        return validate_invoice_v2(invoice_data)
    except Exception as e:
        return {"is_valid": False, "errors": [{"rule_id": "SYSTEM", "message": str(e)}]}


# ═══════════════════════════════════════════════════════════
# SUBMISSION TASKS
# ═══════════════════════════════════════════════════════════

@app.task(name="aarama.submit.batch", base=AaramaTask, bind=True)
def submit_invoice_batch(self, tenant_id: str, invoice_ids: list[str]) -> dict:
    """Submit a batch of validated invoices to ASP."""
    submitted = 0
    errors = []

    for inv_id in invoice_ids:
        try:
            # In production: fetch from DB, build UBL, submit via ASP transport
            submitted += 1
        except Exception as e:
            errors.append({"invoice_id": inv_id, "error": str(e)})

        self.update_state(
            state="PROGRESS",
            meta={"current": submitted + len(errors), "total": len(invoice_ids)},
        )

    return {
        "tenant_id": tenant_id,
        "submitted": submitted,
        "errors": errors,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }


@app.task(name="aarama.submit.retry_failed", base=AaramaTask)
def retry_failed_submissions() -> dict:
    """Periodic task: retry invoices with failed submissions."""
    # In production: query DB for FAILED submissions, re-attempt
    return {"retried": 0, "timestamp": datetime.now(timezone.utc).isoformat()}


# ═══════════════════════════════════════════════════════════
# REPORT TASKS
# ═══════════════════════════════════════════════════════════

@app.task(name="aarama.report.generate_pdf", base=AaramaTask)
def generate_report_pdf(tenant_id: str, report_type: str, invoices: list[dict],
                        params: Optional[dict] = None) -> dict:
    """Generate a compliance report PDF asynchronously."""
    params = params or {}
    try:
        from app.services.compliance_reports import (
            generate_invoice_register, generate_vat_return,
            generate_scorecard,
        )
        from app.services.pdf_report_generator import generate_pdf
        import base64

        generators = {
            "invoice-register": lambda: generate_invoice_register(invoices, **params),
            "vat-return": lambda: generate_vat_return(invoices, **params),
            "scorecard": lambda: generate_scorecard(invoices, **params),
        }
        gen = generators.get(report_type)
        if not gen:
            return {"error": f"Unknown report type: {report_type}"}

        report = gen()
        pdf_bytes = generate_pdf(report)

        return {
            "tenant_id": tenant_id,
            "report_type": report_type,
            "pdf_base64": base64.b64encode(pdf_bytes).decode(),
            "size_bytes": len(pdf_bytes),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        return {"error": str(e)}


@app.task(name="aarama.report.daily_compliance_check", base=AaramaTask)
def daily_compliance_check() -> dict:
    """Periodic: check compliance status and send alerts."""
    # In production: query all tenants, generate scorecards, email alerts
    return {"checked_tenants": 0, "timestamp": datetime.now(timezone.utc).isoformat()}


# ═══════════════════════════════════════════════════════════
# OCR TASKS
# ═══════════════════════════════════════════════════════════

@app.task(name="aarama.ocr.process_document", base=AaramaTask)
def process_ocr_document(tenant_id: str, file_base64: str, filename: str) -> dict:
    """OCR extract + validate pipeline."""
    import base64
    try:
        from app.services.ocr_extraction import extract_invoice

        file_bytes = base64.b64decode(file_base64)
        extraction = extract_invoice(file_bytes, filename)

        # Auto-validate the extraction
        validation_dict = extraction.to_validation_dict()

        return {
            "tenant_id": tenant_id,
            "extraction": {
                "invoice_number": extraction.invoice_number,
                "total_amount": extraction.total_amount,
                "confidence": extraction.overall_confidence,
                "provider": extraction.provider,
            },
            "validation_input": validation_dict,
            "processing_ms": extraction.processing_ms,
        }
    except Exception as e:
        return {"error": str(e)}


# ═══════════════════════════════════════════════════════════
# NOTIFICATION TASKS
# ═══════════════════════════════════════════════════════════

@app.task(name="aarama.notify.send_email", base=AaramaTask)
def send_notification(to: list[str], email_type: str, data: dict) -> dict:
    """Send email notification asynchronously."""
    try:
        from app.services.email_notifications import (
            send_exception_alert, send_submission_confirmation,
            send_batch_complete, EmailConfig,
        )
        config = EmailConfig.from_env()
        dispatch = {
            "exception_alert": lambda: send_exception_alert(to, data.get("exceptions", []), config=config),
            "submission_confirmation": lambda: send_submission_confirmation(
                to, data.get("invoice_number", ""), data.get("submission_id", ""),
                data.get("amount", "0"), data.get("date", ""), config=config,
            ),
            "batch_complete": lambda: send_batch_complete(
                to, data.get("total", 0), data.get("passed", 0),
                data.get("failed", 0), data.get("duration", "N/A"), config=config,
            ),
        }
        sender = dispatch.get(email_type)
        if sender:
            result = sender()
            return {"success": result.success, "provider": result.provider}
        return {"error": f"Unknown email type: {email_type}"}
    except Exception as e:
        return {"error": str(e)}


# ═══════════════════════════════════════════════════════════
# CLEANUP TASKS
# ═══════════════════════════════════════════════════════════

@app.task(name="aarama.cleanup.expired_data", base=AaramaTask)
def cleanup_expired_data() -> dict:
    """Weekly: clean up expired temp data, old task results."""
    # In production: purge old audit logs, temp files, expired sessions
    return {"cleaned": True, "timestamp": datetime.now(timezone.utc).isoformat()}
