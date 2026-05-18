"""
Aarama E-Invoicing — Billing & Metering Service
════════════════════════════════════════════════
Stripe integration for SaaS subscription management.

Plans:
  trial       — 100 invoices/mo, 50 AI resolves, 1 user
  starter     — 500 invoices/mo, 200 AI resolves, 3 users, email support
  pro         — 5,000 invoices/mo, unlimited AI, 10 users, priority
  enterprise  — unlimited, dedicated ASP, custom SLA, SSO

Features:
  - Checkout session creation
  - Subscription lifecycle management
  - Usage metering (API calls, validations, AI resolves)
  - Plan limit enforcement
  - Customer portal link generation
"""

import logging
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Optional

logger = logging.getLogger("aarama.billing")

try:
    import stripe

    stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
except ImportError:
    stripe = None


# ═══════════════════════════════════════════════════════════
# PLANS
# ═══════════════════════════════════════════════════════════


class Plan(str, Enum):
    TRIAL = "trial"
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


@dataclass
class PlanLimits:
    invoices_per_month: int = 100
    ai_resolves_per_month: int = 50
    api_calls_per_minute: int = 60
    users: int = 1
    erp_connections: int = 1
    webhooks: int = 2
    reports_per_month: int = 10
    storage_mb: int = 500
    support: str = "community"
    custom_branding: bool = False
    sso: bool = False


PLAN_LIMITS: dict[str, PlanLimits] = {
    "trial": PlanLimits(
        invoices_per_month=100,
        ai_resolves_per_month=50,
        api_calls_per_minute=60,
        users=1,
        erp_connections=1,
        webhooks=2,
        reports_per_month=10,
        storage_mb=500,
    ),
    "starter": PlanLimits(
        invoices_per_month=500,
        ai_resolves_per_month=200,
        api_calls_per_minute=120,
        users=3,
        erp_connections=2,
        webhooks=5,
        reports_per_month=50,
        storage_mb=2000,
        support="email",
    ),
    "pro": PlanLimits(
        invoices_per_month=5000,
        ai_resolves_per_month=999999,
        api_calls_per_minute=300,
        users=10,
        erp_connections=5,
        webhooks=20,
        reports_per_month=999999,
        storage_mb=10000,
        support="priority",
        custom_branding=True,
    ),
    "enterprise": PlanLimits(
        invoices_per_month=999999,
        ai_resolves_per_month=999999,
        api_calls_per_minute=1000,
        users=999999,
        erp_connections=999999,
        webhooks=999999,
        reports_per_month=999999,
        storage_mb=999999,
        support="dedicated",
        custom_branding=True,
        sso=True,
    ),
}


def get_plan_limits(plan: str) -> PlanLimits:
    return PLAN_LIMITS.get(plan, PLAN_LIMITS["trial"])


# ═══════════════════════════════════════════════════════════
# USAGE METERING
# ═══════════════════════════════════════════════════════════


@dataclass
class UsageRecord:
    tenant_id: str
    metric: str  # "invoices", "ai_resolves", "api_calls", "reports"
    count: int = 1
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class UsageMeter:
    """In-memory usage tracker. Production: Redis sorted sets."""

    def __init__(self):
        self._counters: dict[str, dict[str, int]] = {}  # {tenant_id: {metric: count}}
        self._month_key: str = ""
        self._reset_check()

    def _reset_check(self):
        key = datetime.now(timezone.utc).strftime("%Y-%m")
        if key != self._month_key:
            self._counters.clear()
            self._month_key = key

    def record(self, tenant_id: str, metric: str, count: int = 1):
        """Record usage. Call this from middleware/services."""
        self._reset_check()
        tid = str(tenant_id)
        if tid not in self._counters:
            self._counters[tid] = {}
        self._counters[tid][metric] = self._counters[tid].get(metric, 0) + count

    def get_usage(self, tenant_id: str) -> dict[str, int]:
        """Get current month usage for tenant."""
        self._reset_check()
        return dict(self._counters.get(str(tenant_id), {}))

    def check_limit(
        self, tenant_id: str, metric: str, plan: str
    ) -> tuple[bool, int, int]:
        """
        Check if tenant is within plan limits.
        Returns: (allowed, current_usage, limit)
        """
        self._reset_check()
        limits = get_plan_limits(plan)
        limit_map = {
            "invoices": limits.invoices_per_month,
            "ai_resolves": limits.ai_resolves_per_month,
            "reports": limits.reports_per_month,
        }
        limit = limit_map.get(metric, 999999)
        current = self._counters.get(str(tenant_id), {}).get(metric, 0)
        return current < limit, current, limit

    def get_all_usage(self) -> dict:
        """Admin: get all tenant usage."""
        self._reset_check()
        return dict(self._counters)


# Global meter
_meter = UsageMeter()


def get_meter() -> UsageMeter:
    return _meter


def record_usage(tenant_id, metric: str, count: int = 1):
    _meter.record(str(tenant_id), metric, count)


def check_usage_limit(tenant_id, metric: str, plan: str) -> tuple[bool, int, int]:
    return _meter.check_limit(str(tenant_id), metric, plan)


# ═══════════════════════════════════════════════════════════
# STRIPE CHECKOUT & PORTAL
# ═══════════════════════════════════════════════════════════


async def create_checkout_session(
    tenant_id: str,
    plan: str,
    email: str,
    success_url: str = "https://app.aarama.ae/settings?billing=success",
    cancel_url: str = "https://app.aarama.ae/settings?billing=cancel",
) -> dict:
    """Create a Stripe Checkout session for subscription."""
    if not stripe:
        return {"error": "Stripe not configured", "url": "#"}

    price_map = {
        "starter": os.getenv("STRIPE_PRICE_STARTER", ""),
        "pro": os.getenv("STRIPE_PRICE_PRO", ""),
        "enterprise": os.getenv("STRIPE_PRICE_ENTERPRISE", ""),
    }
    price_id = price_map.get(plan)
    if not price_id:
        return {"error": f"No Stripe price for plan: {plan}"}

    try:
        session = stripe.checkout.Session.create(
            mode="subscription",
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            customer_email=email,
            metadata={"tenant_id": tenant_id, "plan": plan},
            success_url=success_url + "&session_id={CHECKOUT_SESSION_ID}",
            cancel_url=cancel_url,
            subscription_data={"metadata": {"tenant_id": tenant_id}},
        )
        return {"url": session.url, "session_id": session.id}
    except Exception as e:
        logger.error(f"Stripe checkout error: {e}")
        return {"error": str(e)}


async def create_portal_session(
    customer_id: str,
    return_url: str = "https://app.aarama.ae/settings",
) -> dict:
    """Create a Stripe Customer Portal session for self-serve billing management."""
    if not stripe:
        return {"error": "Stripe not configured"}

    try:
        session = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url,
        )
        return {"url": session.url}
    except Exception as e:
        logger.error(f"Stripe portal error: {e}")
        return {"error": str(e)}


# ═══════════════════════════════════════════════════════════
# TENANT PROVISIONING
# ═══════════════════════════════════════════════════════════


@dataclass
class ProvisionRequest:
    name: str
    email: str
    trn: str
    plan: str = "trial"
    emirate: str = ""
    phone: str = ""
    auth0_sub: str = ""  # From Auth0 signup


async def provision_tenant(req: ProvisionRequest, db) -> dict:
    """
    Full tenant provisioning:
    1. Create tenant record
    2. Create admin user
    3. Create Stripe customer (if not trial)
    4. Generate first API key
    5. Seed demo data
    6. Log audit event
    """
    from app.models import Tenant, User, APIKey, AuditLog
    from app.auth import generate_api_key

    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    # 1. Tenant
    config = {"environment": "production", "onboarding_complete": False}
    tenant = Tenant(
        id=tenant_id,
        name=req.name,
        trn=req.trn,
        email=req.email,
        phone=req.phone,
        emirate=req.emirate,
        plan=req.plan,
        monthly_invoice_limit=get_plan_limits(req.plan).invoices_per_month,
        config=config,
    )
    db.add(tenant)

    # 2. Admin user
    user = User(
        id=user_id,
        tenant_id=tenant_id,
        email=req.email,
        full_name=req.name,
        role="admin",
        auth0_id=req.auth0_sub or None,
    )
    db.add(user)

    # 3. Stripe customer (async-safe)
    stripe_customer_id = ""
    if stripe and req.plan != "trial":
        try:
            customer = stripe.Customer.create(
                email=req.email,
                name=req.name,
                metadata={"tenant_id": str(tenant_id), "trn": req.trn},
            )
            stripe_customer_id = customer.id
            config["stripe_customer_id"] = stripe_customer_id
            tenant.config = config
        except Exception as e:
            logger.warning(f"Stripe customer creation failed: {e}")

    # 4. API key
    raw_key, hashed_key = generate_api_key(tenant_id, label="Default")
    api_key = APIKey(
        tenant_id=tenant_id,
        key_hash=hashed_key,
        label="Default API Key",
        scopes=["invoices:read", "invoices:write", "validate", "reports"],
        rate_limit=get_plan_limits(req.plan).api_calls_per_minute,
    )
    db.add(api_key)

    # 5. Audit
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            action="TENANT_PROVISIONED",
            entity_type="tenant",
            entity_id=tenant_id,
            actor_id=user_id,
            actor_label=req.email,
            diff={"plan": req.plan, "trn": req.trn},
        )
    )

    await db.commit()

    logger.info(f"Tenant provisioned: {tenant_id} ({req.name}) plan={req.plan}")

    return {
        "tenant_id": str(tenant_id),
        "user_id": str(user_id),
        "api_key": raw_key,  # Shown once
        "plan": req.plan,
        "limits": get_plan_limits(req.plan).__dict__,
        "stripe_customer_id": stripe_customer_id,
    }
