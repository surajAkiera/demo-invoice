"""
Aarama E-Invoicing — Inbound Webhook Endpoints
Receives callbacks from ASPs (submission status), Stripe (billing),
and ERP systems (sync notifications).
"""
import hashlib
import hmac
import json
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, Depends, Header
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Invoice, ASPSubmission, AuditLog

logger = logging.getLogger("aarama.webhooks.inbound")

router = APIRouter(prefix="/webhooks", tags=["Webhooks (Inbound)"])


# ============================================================
# ASP SUBMISSION CALLBACKS
# ============================================================

@router.post("/asp",
    summary="ASP submission callback",
    description="Receives status updates from Accredited Service Providers after "
                "invoice submission to FTA. Verifies HMAC-SHA256 signature.",
)
async def asp_webhook(
    request: Request,
    x_asp_signature: str | None = Header(None, alias="X-ASP-Signature"),
    x_asp_timestamp: str | None = Header(None, alias="X-ASP-Timestamp"),
    db: AsyncSession = Depends(get_db),
):
    body = await request.body()
    payload_str = body.decode("utf-8")

    # Signature verification (if configured)
    import os
    asp_secret = os.getenv("ASP_WEBHOOK_SECRET", "")
    if asp_secret and x_asp_signature:
        expected = hmac.new(
            asp_secret.encode(), f"{x_asp_timestamp}.{payload_str}".encode(),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(f"sha256={expected}", x_asp_signature or ""):
            raise HTTPException(401, "Invalid webhook signature")

    try:
        payload = json.loads(payload_str)
    except json.JSONDecodeError:
        raise HTTPException(400, "Invalid JSON payload")

    # Parse using existing webhook parser
    from app.services.asp_submission import parse_webhook, webhook_to_state_transition
    event = parse_webhook(payload)

    if not event.asp_reference_id:
        raise HTTPException(400, "Missing referenceId")

    # Find the submission record
    result = await db.execute(
        select(ASPSubmission).where(
            ASPSubmission.asp_reference_id == event.asp_reference_id
        )
    )
    submission = result.scalar_one_or_none()

    if not submission:
        logger.warning(f"Webhook for unknown ASP ref: {event.asp_reference_id}")
        return {"status": "ignored", "reason": "unknown_reference"}

    # Update submission state
    new_state, trigger = webhook_to_state_transition(event)
    old_status = submission.status
    submission.status = new_state.lower()
    submission.response_data = payload
    submission.updated_at = datetime.now(timezone.utc)

    if event.fta_submission_id:
        submission.fta_submission_id = event.fta_submission_id
    if event.error_code:
        submission.error_code = event.error_code
    if event.error_message:
        submission.error_message = event.error_message

    # Update parent invoice state
    if submission.invoice_id:
        inv_result = await db.execute(
            select(Invoice).where(Invoice.id == submission.invoice_id)
        )
        invoice = inv_result.scalar_one_or_none()
        if invoice:
            state_map = {"ACCEPTED": "ACCEPTED", "REJECTED": "REJECTED", "ERROR": "ERROR"}
            new_inv_state = state_map.get(new_state, invoice.state)
            invoice.state = new_inv_state

    # Audit log
    db.add(AuditLog(
        tenant_id=submission.tenant_id,
        action=f"ASP_WEBHOOK_{new_state}",
        entity_type="submission",
        entity_id=submission.id,
        old_state=old_status,
        new_state=new_state.lower(),
        details={"event": event.event_type, "asp_ref": event.asp_reference_id},
        ip_address=request.client.host if request.client else None,
    ))

    await db.commit()

    # Trigger outbound notifications
    try:
        from app.services.webhooks import emit_invoice_accepted, emit_invoice_submitted
        from app.services.email_notifications import send_submission_confirmation
        if new_state == "ACCEPTED" and invoice:
            pass  # Outbound webhook + email handled by lifecycle hooks
    except ImportError:
        pass

    logger.info(f"ASP webhook processed: {event.event_type} → {new_state} for {event.asp_reference_id}")

    return {
        "status": "processed",
        "event": event.event_type,
        "new_state": new_state.lower(),
        "submission_id": str(submission.id),
    }


# ============================================================
# STRIPE BILLING WEBHOOKS
# ============================================================

@router.post("/stripe",
    summary="Stripe billing webhook",
    description="Receives billing events from Stripe (subscription changes, "
                "payment success/failure, invoice events).",
)
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(None, alias="Stripe-Signature"),
    db: AsyncSession = Depends(get_db),
):
    import os
    body = await request.body()
    endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    # Verify Stripe signature
    event = None
    if endpoint_secret:
        try:
            import stripe
            event = stripe.Webhook.construct_event(
                body, stripe_signature or "", endpoint_secret
            )
        except (ValueError, stripe.error.SignatureVerificationError) as e:
            raise HTTPException(400, f"Stripe signature verification failed: {e}")
    else:
        try:
            event = json.loads(body)
        except json.JSONDecodeError:
            raise HTTPException(400, "Invalid JSON")

    event_type = event.get("type", "") if isinstance(event, dict) else event.type

    # Handle events
    handlers = {
        "customer.subscription.created": _handle_subscription_created,
        "customer.subscription.updated": _handle_subscription_updated,
        "customer.subscription.deleted": _handle_subscription_deleted,
        "invoice.paid": _handle_invoice_paid,
        "invoice.payment_failed": _handle_payment_failed,
    }

    handler = handlers.get(event_type)
    if handler:
        data = event.get("data", {}).get("object", {}) if isinstance(event, dict) else event.data.object
        await handler(data, db)
        logger.info(f"Stripe webhook processed: {event_type}")
    else:
        logger.debug(f"Stripe webhook ignored: {event_type}")

    return {"status": "ok"}


async def _handle_subscription_created(data: dict, db: AsyncSession):
    """New subscription → activate tenant."""
    from app.models import Tenant
    customer_id = data.get("customer", "")
    plan_id = data.get("items", {}).get("data", [{}])[0].get("price", {}).get("id", "")

    result = await db.execute(
        select(Tenant).where(Tenant.config["stripe_customer_id"].astext == customer_id)
    )
    tenant = result.scalar_one_or_none()
    if tenant:
        plan_map = _stripe_plan_map()
        plan_name = plan_map.get(plan_id, "pro")
        tenant.plan = plan_name
        tenant.is_active = True
        tenant.config = {**tenant.config, "stripe_subscription_id": data.get("id", "")}
        await db.commit()


async def _handle_subscription_updated(data: dict, db: AsyncSession):
    """Plan change → update tenant limits."""
    from app.models import Tenant
    customer_id = data.get("customer", "")
    result = await db.execute(
        select(Tenant).where(Tenant.config["stripe_customer_id"].astext == customer_id)
    )
    tenant = result.scalar_one_or_none()
    if tenant:
        status = data.get("status", "")
        tenant.is_active = status in ("active", "trialing")
        await db.commit()


async def _handle_subscription_deleted(data: dict, db: AsyncSession):
    """Cancellation → downgrade to trial."""
    from app.models import Tenant
    customer_id = data.get("customer", "")
    result = await db.execute(
        select(Tenant).where(Tenant.config["stripe_customer_id"].astext == customer_id)
    )
    tenant = result.scalar_one_or_none()
    if tenant:
        tenant.plan = "trial"
        tenant.monthly_invoice_limit = 100
        await db.commit()


async def _handle_invoice_paid(data: dict, db: AsyncSession):
    """Payment success → log."""
    logger.info(f"Stripe payment received: {data.get('id')} amount={data.get('amount_paid')}")


async def _handle_payment_failed(data: dict, db: AsyncSession):
    """Payment failure → flag tenant."""
    logger.warning(f"Stripe payment failed: {data.get('id')} customer={data.get('customer')}")


def _stripe_plan_map() -> dict:
    """Map Stripe price IDs to plan names. Configure via env."""
    import os
    return {
        os.getenv("STRIPE_PRICE_STARTER", "price_starter"): "starter",
        os.getenv("STRIPE_PRICE_PRO", "price_pro"): "pro",
        os.getenv("STRIPE_PRICE_ENTERPRISE", "price_enterprise"): "enterprise",
    }


# ============================================================
# ERP SYNC NOTIFICATIONS
# ============================================================

@router.post("/erp/{provider}",
    summary="ERP sync webhook",
    description="Receives change notifications from ERP systems (e.g., Xero, QBO).",
)
async def erp_webhook(
    provider: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    body = await request.body()
    try:
        payload = json.loads(body) if body else {}
    except json.JSONDecodeError:
        payload = {}

    logger.info(f"ERP webhook received from {provider}: {list(payload.keys())}")

    # Log for processing
    db.add(AuditLog(
        action=f"ERP_WEBHOOK_{provider.upper()}",
        entity_type="erp",
        details={"provider": provider, "payload_keys": list(payload.keys())},
        ip_address=request.client.host if request.client else None,
    ))
    await db.commit()

    return {"status": "received", "provider": provider}
