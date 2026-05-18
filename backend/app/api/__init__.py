from app.api.invoices import router as invoice_router
from app.api.endpoints import (
    dashboard_router, vendor_router, exception_router,
    analytics_router, audit_router,
)
from app.api.ai_resolver import router as ai_resolver_router
from app.api.reports import router as reports_router
from app.api.platform import router as platform_router
from app.api.webhooks_inbound import router as webhook_inbound_router
from app.api.auth_routes import router as auth_router

__all__ = [
    "invoice_router", "dashboard_router", "vendor_router",
    "exception_router", "analytics_router", "audit_router",
    "ai_resolver_router", "reports_router", "platform_router",
    "webhook_inbound_router", "auth_router",
]
