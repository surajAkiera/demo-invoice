"""
Aarama E-Invoicing — Auth0 Integration (Session 18)
OIDC-compliant JWT verification via Auth0 JWKS.

Integrates with the existing auth.py AuthContext system:
  - Verifies RS256 tokens from Auth0
  - Caches JWKS public keys (refresh on key rotation)
  - Maps Auth0 claims → tenant_id, role, permissions
  - Falls back to DEV_TENANT when AUTH0_DOMAIN is not configured

Configuration (env vars):
  AUTH0_DOMAIN       — e.g. "aarama.us.auth0.com"
  AUTH0_AUDIENCE     — e.g. "https://api.aarama.ae"
  AUTH0_ALGORITHMS   — default "RS256"

Usage in auth.py:
  Replace or augment _resolve_jwt_auth() to call verify_auth0_token()
"""
import os
import time
import json
import logging
from dataclasses import dataclass, field
from typing import Optional
from functools import lru_cache

import jwt
from jwt import PyJWKClient, PyJWK

logger = logging.getLogger("aarama.auth0")


@dataclass
class Auth0Config:
    domain: str = ""                    # e.g. "aarama.us.auth0.com"
    audience: str = ""                  # e.g. "https://api.aarama.ae"
    algorithms: list[str] = field(default_factory=lambda: ["RS256"])
    issuer: str = ""                    # auto-derived from domain
    jwks_uri: str = ""                  # auto-derived from domain
    namespace: str = "https://aarama.ae/"  # custom claim namespace

    @classmethod
    def from_env(cls) -> "Auth0Config":
        domain = os.getenv("AUTH0_DOMAIN", "")
        audience = os.getenv("AUTH0_AUDIENCE", "")
        algorithms = os.getenv("AUTH0_ALGORITHMS", "RS256").split(",")
        namespace = os.getenv("AUTH0_NAMESPACE", "https://aarama.ae/")

        config = cls(
            domain=domain,
            audience=audience,
            algorithms=algorithms,
            namespace=namespace,
        )
        if domain:
            config.issuer = f"https://{domain}/"
            config.jwks_uri = f"https://{domain}/.well-known/jwks.json"
        return config

    @property
    def is_configured(self) -> bool:
        return bool(self.domain and self.audience)


@dataclass
class Auth0Claims:
    """Parsed and validated Auth0 token claims."""
    sub: str = ""                  # Auth0 user ID (e.g. "auth0|abc123")
    email: str = ""
    email_verified: bool = False
    name: str = ""
    tenant_id: str = ""            # From custom claim or app_metadata
    role: str = "user"             # From custom claim or roles
    permissions: list[str] = field(default_factory=list)
    raw_claims: dict = field(default_factory=dict)


# ═══════════════════════════════════════════════════════════
# JWKS CLIENT (cached, thread-safe)
# ═══════════════════════════════════════════════════════════

_jwks_clients: dict[str, PyJWKClient] = {}
_jwks_cache_ttl = 600  # Cache JWKS for 10 minutes
_jwks_last_refresh: dict[str, float] = {}


def _get_jwks_client(config: Auth0Config) -> PyJWKClient:
    """Get or create a JWKS client for the Auth0 domain."""
    if not config.jwks_uri:
        raise ValueError("Auth0 JWKS URI not configured")

    uri = config.jwks_uri
    now = time.time()

    if uri in _jwks_clients and (now - _jwks_last_refresh.get(uri, 0)) < _jwks_cache_ttl:
        return _jwks_clients[uri]

    client = PyJWKClient(uri, cache_keys=True)
    _jwks_clients[uri] = client
    _jwks_last_refresh[uri] = now
    return client


# ═══════════════════════════════════════════════════════════
# TOKEN VERIFICATION
# ═══════════════════════════════════════════════════════════

def verify_auth0_token(
    token: str,
    config: Optional[Auth0Config] = None,
) -> Auth0Claims:
    """
    Verify an Auth0 JWT token and extract claims.

    Args:
        token: Raw JWT bearer token
        config: Auth0 configuration (defaults to env-based)

    Returns:
        Auth0Claims with user info and tenant mapping

    Raises:
        jwt.InvalidTokenError: Token is invalid, expired, or audience mismatch
        ValueError: Auth0 not configured
    """
    if config is None:
        config = Auth0Config.from_env()

    if not config.is_configured:
        raise ValueError("Auth0 not configured: set AUTH0_DOMAIN and AUTH0_AUDIENCE")

    # Get signing key from JWKS
    jwks_client = _get_jwks_client(config)
    signing_key = jwks_client.get_signing_key_from_jwt(token)

    # Verify token
    payload = jwt.decode(
        token,
        signing_key.key,
        algorithms=config.algorithms,
        audience=config.audience,
        issuer=config.issuer,
        options={
            "verify_exp": True,
            "verify_aud": True,
            "verify_iss": True,
        },
    )

    # Map claims
    ns = config.namespace
    claims = Auth0Claims(
        sub=payload.get("sub", ""),
        email=payload.get(f"{ns}email") or payload.get("email", ""),
        email_verified=payload.get("email_verified", False),
        name=payload.get(f"{ns}name") or payload.get("name", ""),
        tenant_id=payload.get(f"{ns}tenant_id", ""),
        role=_extract_role(payload, ns),
        permissions=payload.get("permissions", []),
        raw_claims=payload,
    )

    return claims


def _extract_role(payload: dict, namespace: str) -> str:
    """Extract user role from Auth0 claims."""
    # Check custom namespace first
    role = payload.get(f"{namespace}role", "")
    if role:
        return role

    # Check Auth0 RBAC roles
    roles = payload.get(f"{namespace}roles", [])
    if not roles:
        roles = payload.get("https://aarama.ae/roles", [])

    if "admin" in roles or "Admin" in roles:
        return "admin"
    elif "manager" in roles:
        return "manager"
    elif roles:
        return roles[0]
    return "user"


# ═══════════════════════════════════════════════════════════
# INTEGRATION HELPER — maps Auth0Claims to auth.py AuthContext
# ═══════════════════════════════════════════════════════════

def auth0_to_auth_context(claims: Auth0Claims):
    """
    Convert Auth0Claims → auth.py AuthContext.
    Import auth.py lazily to avoid circular deps.
    """
    import uuid

    # Map tenant_id (Auth0 custom claim → UUID)
    tenant_id = None
    if claims.tenant_id:
        try:
            tenant_id = uuid.UUID(claims.tenant_id)
        except ValueError:
            pass

    # Fallback to DEV_TENANT if no tenant claim
    if not tenant_id:
        from app.auth import DEV_TENANT
        tenant_id = DEV_TENANT
        logger.warning(f"No tenant_id in Auth0 claims for {claims.sub}, using DEV_TENANT")

    # Build AuthContext (import from existing auth module)
    from app.auth import AuthContext
    return AuthContext(
        user_id=uuid.uuid5(uuid.NAMESPACE_URL, claims.sub),
        tenant_id=tenant_id,
        email=claims.email,
        role=claims.role,
        auth_method="auth0",
        permissions=claims.permissions,
    )


def is_auth0_configured() -> bool:
    """Quick check if Auth0 env vars are set."""
    return bool(os.getenv("AUTH0_DOMAIN") and os.getenv("AUTH0_AUDIENCE"))
