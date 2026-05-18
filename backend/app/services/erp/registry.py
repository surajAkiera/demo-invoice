"""
Aarama E-Invoicing — ERP Connector Registry
Factory pattern for creating connectors + sync orchestrator.
"""
from typing import Optional

from . import (
    ERPConnector, ERPCredentials, ERPProvider,
    FieldMapping, SyncResult,
)
from .zoho_books import ZohoBooksConnector
from .tally_prime import TallyPrimeConnector
from .sap_b1 import SAPBusinessOneConnector
from .xero import XeroConnector
from .quickbooks import QuickBooksConnector


# ═══════════════════════════════════════════════════════════
# REGISTRY
# ═══════════════════════════════════════════════════════════

_CONNECTORS = {
    ERPProvider.ZOHO_BOOKS: ZohoBooksConnector,
    ERPProvider.TALLY_PRIME: TallyPrimeConnector,
    ERPProvider.SAP_B1: SAPBusinessOneConnector,
    ERPProvider.QUICKBOOKS: QuickBooksConnector,
    ERPProvider.XERO: XeroConnector,
}


def get_connector(credentials: ERPCredentials,
                  custom_mappings: list[FieldMapping] = None) -> ERPConnector:
    """Create a connector instance for the given provider."""
    cls = _CONNECTORS.get(credentials.provider)
    if cls is None:
        raise ValueError(
            f"Unsupported ERP provider: {credentials.provider}. "
            f"Supported: {', '.join(p.value for p in _CONNECTORS)}"
        )
    return cls(credentials, custom_mappings)


def supported_providers() -> list[dict]:
    """List all supported ERP providers with metadata."""
    return [
        {
            "id": ERPProvider.ZOHO_BOOKS.value,
            "name": "Zoho Books",
            "auth_type": "oauth2",
            "description": "Cloud accounting for UAE SMEs. OAuth 2.0 with refresh token.",
            "setup_url": "https://api-console.zoho.com/",
            "required_fields": ["client_id", "client_secret", "refresh_token", "organization_id"],
            "features": ["fetch_invoices", "push_status", "credit_notes"],
        },
        {
            "id": ERPProvider.TALLY_PRIME.value,
            "name": "Tally Prime",
            "auth_type": "network",
            "description": "Desktop accounting for trading businesses. XML over HTTP (local).",
            "setup_url": None,
            "required_fields": ["tally_host", "tally_port", "company_name"],
            "features": ["fetch_invoices", "credit_notes", "debit_notes"],
        },
        {
            "id": ERPProvider.SAP_B1.value,
            "name": "SAP Business One",
            "auth_type": "session",
            "description": "Mid-market ERP. Service Layer REST API.",
            "setup_url": None,
            "required_fields": ["base_url", "organization_id", "api_key", "api_secret"],
            "features": ["fetch_invoices", "push_status", "credit_notes", "debit_notes"],
        },
        {
            "id": ERPProvider.XERO.value,
            "name": "Xero",
            "auth_type": "oauth2",
            "description": "Cloud accounting for SMEs and professional services. OAuth 2.0 with PKCE.",
            "setup_url": "https://developer.xero.com/app/manage",
            "required_fields": ["client_id", "client_secret", "refresh_token", "organization_id"],
            "features": ["fetch_invoices", "push_status", "credit_notes"],
        },
        {
            "id": ERPProvider.QUICKBOOKS.value,
            "name": "QuickBooks Online",
            "auth_type": "oauth2",
            "description": "Popular cloud accounting by Intuit. OAuth 2.0 with realm-based multi-tenancy.",
            "setup_url": "https://developer.intuit.com/",
            "required_fields": ["client_id", "client_secret", "refresh_token", "organization_id"],
            "features": ["fetch_invoices", "push_status", "credit_notes", "custom_fields"],
        },
    ]


def check_connection(credentials: ERPCredentials) -> dict:
    """Test connectivity to an ERP system."""
    try:
        connector = get_connector(credentials)
        ok, message = connector.test_connection()
        return {"success": ok, "message": message, "provider": credentials.provider.value}
    except Exception as e:
        return {"success": False, "message": str(e), "provider": credentials.provider.value}


def sync_invoices(credentials: ERPCredentials,
                  custom_mappings: list[FieldMapping] = None,
                  since=None, limit: int = 100) -> SyncResult:
    """Run full sync: authenticate → fetch → map → return for validation."""
    connector = get_connector(credentials, custom_mappings)
    return connector.sync(since=since, limit=limit)


def map_single(credentials: ERPCredentials, raw_data: dict,
               custom_mappings: list[FieldMapping] = None):
    """Map a single raw ERP invoice to Aarama format (no fetch)."""
    connector = get_connector(credentials, custom_mappings)
    if hasattr(connector, "map_from_raw"):
        return connector.map_from_raw(raw_data)
    raise ValueError(f"Connector {credentials.provider} doesn't support direct mapping")
