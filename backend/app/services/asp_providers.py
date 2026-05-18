"""
Aarama E-Invoicing — Real ASP Provider Integration (Session 16)
Production configurations for UAE-accredited ASP providers.

Supported ASPs:
  1. ClearTax — peppol.cleartax.ae (REST API)
  2. Cygnet   — cygnet.ae (SOAP/REST hybrid)
  3. Flick    — flick.network (REST API)

Each provider config includes:
  - Authentication (API key, OAuth2, or certificate)
  - Endpoint URLs (submission, status, cancel)
  - Document format requirements
  - Rate limits and retry policy
"""
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable
import hashlib
import uuid
from datetime import datetime, timezone


class RealASPProvider(str, Enum):
    CLEARTAX = "cleartax"
    CYGNET = "cygnet"
    FLICK = "flick"


@dataclass
class ASPEndpoints:
    """Provider-specific API endpoints."""
    submit: str = ""
    status: str = ""
    cancel: str = ""
    batch_submit: str = ""
    webhook_register: str = ""
    health: str = ""


@dataclass
class ASPAuthConfig:
    """Provider authentication configuration."""
    method: str = "api_key"   # api_key, oauth2, certificate
    api_key: str = ""
    client_id: str = ""
    client_secret: str = ""
    certificate_path: str = ""
    certificate_password: str = ""
    token_url: str = ""
    scope: str = ""


@dataclass
class ASPProviderConfig:
    """Complete configuration for a real ASP provider."""
    provider: RealASPProvider
    display_name: str
    base_url: str
    endpoints: ASPEndpoints
    auth: ASPAuthConfig
    participant_id: str = ""
    peppol_id: str = ""
    timeout_secs: int = 30
    max_retries: int = 3
    rate_limit_per_minute: int = 60
    batch_max_size: int = 100
    supported_doc_types: list[str] = field(default_factory=lambda: ["380", "381", "383", "389"])
    requires_ubl: bool = True
    api_version: str = "v1"

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and (self.auth.api_key or self.auth.client_id))


# ═══════════════════════════════════════════════════════════
# PROVIDER CONFIGS (from environment)
# ═══════════════════════════════════════════════════════════

def cleartax_config() -> ASPProviderConfig:
    """ClearTax UAE — REST API, API key auth."""
    base = os.getenv("CLEARTAX_BASE_URL", "https://api.peppol.cleartax.ae")
    return ASPProviderConfig(
        provider=RealASPProvider.CLEARTAX,
        display_name="ClearTax UAE",
        base_url=base,
        endpoints=ASPEndpoints(
            submit=f"{base}/v2/invoices",
            status=f"{base}/v2/invoices/{{invoice_id}}/status",
            cancel=f"{base}/v2/invoices/{{invoice_id}}/cancel",
            batch_submit=f"{base}/v2/invoices/batch",
            health=f"{base}/health",
        ),
        auth=ASPAuthConfig(
            method="api_key",
            api_key=os.getenv("CLEARTAX_API_KEY", ""),
        ),
        participant_id=os.getenv("CLEARTAX_PARTICIPANT_ID", ""),
        peppol_id=os.getenv("CLEARTAX_PEPPOL_ID", ""),
        rate_limit_per_minute=120,
        batch_max_size=200,
        api_version="v2",
    )


def cygnet_config() -> ASPProviderConfig:
    """Cygnet UAE — REST API with OAuth2."""
    base = os.getenv("CYGNET_BASE_URL", "https://api.cygnet.ae/einvoice")
    return ASPProviderConfig(
        provider=RealASPProvider.CYGNET,
        display_name="Cygnet E-Invoicing",
        base_url=base,
        endpoints=ASPEndpoints(
            submit=f"{base}/api/v1/submit",
            status=f"{base}/api/v1/status/{{invoice_id}}",
            cancel=f"{base}/api/v1/cancel/{{invoice_id}}",
            batch_submit=f"{base}/api/v1/submit/batch",
            webhook_register=f"{base}/api/v1/webhooks",
            health=f"{base}/api/v1/health",
        ),
        auth=ASPAuthConfig(
            method="oauth2",
            client_id=os.getenv("CYGNET_CLIENT_ID", ""),
            client_secret=os.getenv("CYGNET_CLIENT_SECRET", ""),
            token_url=os.getenv("CYGNET_TOKEN_URL", f"{base}/oauth/token"),
            scope="einvoice:submit einvoice:read",
        ),
        participant_id=os.getenv("CYGNET_PARTICIPANT_ID", ""),
        rate_limit_per_minute=60,
        batch_max_size=100,
    )


def flick_config() -> ASPProviderConfig:
    """Flick Network — REST API, API key auth."""
    base = os.getenv("FLICK_BASE_URL", "https://api.flick.network/uae")
    return ASPProviderConfig(
        provider=RealASPProvider.FLICK,
        display_name="Flick Network",
        base_url=base,
        endpoints=ASPEndpoints(
            submit=f"{base}/v1/documents/send",
            status=f"{base}/v1/documents/{{invoice_id}}",
            cancel=f"{base}/v1/documents/{{invoice_id}}/void",
            health=f"{base}/v1/health",
        ),
        auth=ASPAuthConfig(
            method="api_key",
            api_key=os.getenv("FLICK_API_KEY", ""),
        ),
        participant_id=os.getenv("FLICK_PARTICIPANT_ID", ""),
        peppol_id=os.getenv("FLICK_PEPPOL_ID", ""),
        rate_limit_per_minute=100,
        batch_max_size=50,
    )


def get_asp_config(provider_name: Optional[str] = None) -> ASPProviderConfig:
    """Get ASP config for the configured or specified provider."""
    name = (provider_name or os.getenv("ASP_PROVIDER", "sandbox")).lower()
    configs = {
        "cleartax": cleartax_config,
        "cygnet": cygnet_config,
        "flick": flick_config,
    }
    factory = configs.get(name)
    if not factory:
        raise ValueError(f"Unknown ASP provider: {name}. Options: {list(configs.keys())}")
    return factory()


# ═══════════════════════════════════════════════════════════
# TRANSPORT LAYER (extends asp_submission.py PeppolTransport)
# ═══════════════════════════════════════════════════════════

def build_real_transport(config: ASPProviderConfig):
    """
    Build an HTTP transport function compatible with PeppolTransport.
    Returns a callable(url, headers, payload, timeout) -> dict.
    """
    import httpx

    # OAuth2 token cache
    _token_cache = {"token": None, "expires_at": 0}

    def _get_auth_headers() -> dict:
        """Build auth headers based on provider auth method."""
        if config.auth.method == "api_key":
            return {"Authorization": f"Bearer {config.auth.api_key}"}

        elif config.auth.method == "oauth2":
            import time
            if _token_cache["token"] and time.time() < _token_cache["expires_at"]:
                return {"Authorization": f"Bearer {_token_cache['token']}"}

            # Fetch new token
            with httpx.Client(timeout=15) as client:
                resp = client.post(
                    config.auth.token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": config.auth.client_id,
                        "client_secret": config.auth.client_secret,
                        "scope": config.auth.scope,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    _token_cache["token"] = data["access_token"]
                    _token_cache["expires_at"] = time.time() + data.get("expires_in", 3600) - 60
                    return {"Authorization": f"Bearer {_token_cache['token']}"}
                raise Exception(f"OAuth2 token fetch failed: {resp.status_code}")

        return {}

    def http_send(url: str, headers: dict, payload: dict, timeout: int = 30) -> dict:
        """Actual HTTP call to ASP provider."""
        auth_headers = _get_auth_headers()
        all_headers = {**headers, **auth_headers, "Content-Type": "application/json"}

        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, json=payload, headers=all_headers)
            if resp.status_code in (200, 201, 202):
                return resp.json()
            return {
                "status": "error",
                "errorCode": f"HTTP_{resp.status_code}",
                "errorMessage": resp.text[:500],
            }

    return http_send


def create_production_pipeline(provider_name: Optional[str] = None):
    """
    Create a fully wired production submission pipeline.
    Returns (PeppolTransport, ASPConfig) ready for submit_invoice().
    """
    from app.services.asp_submission import PeppolTransport, ASPConfig as BaseASPConfig

    asp_config = get_asp_config(provider_name)
    if not asp_config.is_configured:
        raise ValueError(f"{asp_config.display_name} is not configured. Set API credentials in env.")

    transport = PeppolTransport(http_send=build_real_transport(asp_config))

    base_config = BaseASPConfig(
        provider=asp_config.provider.value,
        api_key=asp_config.auth.api_key or asp_config.auth.client_id,
        base_url=asp_config.base_url,
        participant_id=asp_config.participant_id,
        timeout_secs=asp_config.timeout_secs,
    )

    return transport, base_config
