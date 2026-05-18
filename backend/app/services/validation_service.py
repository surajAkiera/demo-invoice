"""
Validation Service v2 — FastAPI integration layer
Connects validation_engine_v2.py (140+ rules) to SQLAlchemy ORM models.
Called from invoice API endpoints (create, revalidate).

Drop-in replacement for v1 validation_service.py.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Invoice, ValidationResult, Exception_, InvoiceStateHistory
from app.services.validation_engine_v2 import (
    validate_invoice, run_validation, InvoiceData,
    ValidationReport, ValidationOutcome, can_transition,
)


async def validate_and_transition(
    db: AsyncSession,
    invoice: Invoice,
    tenant_trn: str = "100234567890003",
    skip_peppol: bool = True,
) -> ValidationOutcome:
    """
    Full validation pipeline for an invoice:
    1. Convert ORM -> InvoiceData (v2 semantic model)
    2. Run 140+ rule validation engine v2.1
    3. Persist ValidationResult rows
    4. Create Exception_ rows for failures
    5. Transition state + record history

    Returns ValidationOutcome for API response.
    """
    # Step 1: Convert ORM model to v2 data contract
    inv_data = InvoiceData.from_orm(invoice, tenant_trn=tenant_trn)

    # Step 2: Transition to VALIDATING if needed
    old_state = invoice.state
    if old_state != "VALIDATING":
        if can_transition(old_state, "VALIDATING"):
            invoice.state = "VALIDATING"
            invoice.processing_started_at = datetime.now(timezone.utc)
            db.add(InvoiceStateHistory(
                invoice_id=invoice.id,
                from_state=old_state,
                to_state="VALIDATING",
                trigger="validation_started",
                actor_type="system",
            ))
            await db.flush()
        else:
            # Can't validate from current state
            return ValidationOutcome(
                report=ValidationReport(invoice_id=str(invoice.id)),
                new_state=old_state,
                trigger="blocked",
                state_transition_allowed=False,
            )

    # Step 3: Run validation engine v2.1
    outcome = run_validation(inv_data, current_state="VALIDATING", skip_peppol=skip_peppol)

    # Step 4: Clear old validation results
    from sqlalchemy import delete
    await db.execute(
        delete(ValidationResult).where(ValidationResult.invoice_id == invoice.id)
    )

    # Step 5: Persist new validation results
    for r in outcome.report.results:
        # Stringify enum values for DB storage
        severity_str = r.severity.value if hasattr(r.severity, 'value') else str(r.severity)
        category_str = r.rule_category.value if hasattr(r.rule_category, 'value') else str(r.rule_category)
        db.add(ValidationResult(
            invoice_id=invoice.id,
            rule_id=r.rule_id,
            rule_category=category_str,
            passed=r.passed,
            severity=severity_str,
            error_code=r.error_code,
            error_message=r.error_message,
            field_path=r.field_path,
            expected_value=r.expected_value,
            actual_value=r.actual_value,
            engine_version=outcome.report.engine_version,
        ))

    # Step 6: Create exceptions for failures
    if outcome.exceptions_to_create:
        for exc_data in outcome.exceptions_to_create:
            db.add(Exception_(
                invoice_id=invoice.id,
                exception_type=exc_data["exception_type"],
                priority=exc_data["priority"],
                status=exc_data["status"],
                agent_action=exc_data["agent_action"],
                resolution_details=exc_data.get("details"),
            ))

    # Step 7: Transition to final state
    invoice.state = outcome.new_state
    invoice.processing_completed_at = datetime.now(timezone.utc)
    db.add(InvoiceStateHistory(
        invoice_id=invoice.id,
        from_state="VALIDATING",
        to_state=outcome.new_state,
        trigger=outcome.trigger,
        actor_type="system",
        details={
            "passed": outcome.report.passed,
            "total_rules": outcome.report.total_rules,
            "critical_failures": outcome.report.critical_failures,
            "high_failures": outcome.report.high_failures,
            "engine_version": outcome.report.engine_version,
        },
    ))

    await db.flush()

    return outcome
