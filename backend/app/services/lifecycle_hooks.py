"""
Aarama E-Invoicing — Invoice Lifecycle Hooks (Integration Layer)
Fires side-effects after key pipeline events.

Called from API endpoints — NOT from pure services (keeps services testable).

Events:
  after_validation  → email exception alert (if failures)
  after_submission   → email submission confirmation
  after_batch        → email batch summary
  after_ocr          → queue validation (if Celery available)
"""
import logging
from typing import Optional

logger = logging.getLogger("aarama.lifecycle")


def after_validation(
    invoice_number: str,
    is_valid: bool,
    failures: list[dict],
    tenant_email: Optional[str] = None,
):
    """Fire after invoice validation completes."""
    if is_valid or not failures or not tenant_email:
        return

    try:
        from app.services.email_notifications import (
            send_exception_alert, EmailConfig,
        )
        config = EmailConfig.from_env()
        exceptions = [
            {"invoice_number": invoice_number, "error": f.get("message", f.get("rule_id", "Unknown"))}
            for f in failures[:10]
        ]
        result = send_exception_alert([tenant_email], exceptions, config=config)
        logger.info(f"Exception alert sent for {invoice_number}: {result.provider}")
    except Exception as e:
        logger.warning(f"Failed to send exception alert: {e}")


def after_submission(
    invoice_number: str,
    submission_id: str,
    amount: str,
    date_str: str,
    buyer_name: str = "",
    tenant_email: Optional[str] = None,
):
    """Fire after successful ASP submission."""
    if not tenant_email:
        return

    try:
        from app.services.email_notifications import (
            send_submission_confirmation, EmailConfig,
        )
        config = EmailConfig.from_env()
        result = send_submission_confirmation(
            [tenant_email], invoice_number, submission_id,
            amount, date_str, buyer_name, config=config,
        )
        logger.info(f"Submission confirmation sent for {invoice_number}: {result.provider}")
    except Exception as e:
        logger.warning(f"Failed to send submission confirmation: {e}")


def after_batch(
    total: int,
    passed: int,
    failed: int,
    duration: str,
    tenant_email: Optional[str] = None,
):
    """Fire after bulk validation/upload completes."""
    if not tenant_email:
        return

    try:
        from app.services.email_notifications import (
            send_batch_complete, EmailConfig,
        )
        config = EmailConfig.from_env()
        result = send_batch_complete(
            [tenant_email], total, passed, failed, duration, config=config,
        )
        logger.info(f"Batch complete email sent: {result.provider}")
    except Exception as e:
        logger.warning(f"Failed to send batch complete email: {e}")


def try_queue_async(task_name: str, **kwargs) -> Optional[str]:
    """
    Try to queue a Celery task. Returns task_id if Celery is available,
    None if not (caller should fall back to sync).
    """
    try:
        from app.tasks import app as celery_app
        task = celery_app.send_task(task_name, kwargs=kwargs)
        return task.id
    except Exception:
        return None
