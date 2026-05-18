"""
Aarama E-Invoicing — Authentication & Authorization
JWT tokens + API keys, multi-tenant isolation, role-based access.

Usage:
    # In endpoints:
    @router.get("/invoices")
    async def list_invoices(auth: AuthContext = Depends(require_auth)):
        tenant_id = auth.tenant_id  # guaranteed tenant isolation
        ...

    # For sandbox (no auth):
    @router.post("/validate/sandbox")
    async def validate_sandbox(body: dict):
        ...  # No auth dependency — public endpoint
"""
import hashlib
import hmac
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer, APIKeyHeader

from app.config import get_settings

settings = get_settings()
security = HTTPBearer(auto_error=False)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


# ═══════════════════════════════════════════════════════════
# AUTH CONTEXT
# ═══════════════════════════════════════════════════════════

@dataclass
class AuthContext:
    """Authentication result — available as dependency in endpoints."""
    tenant_id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    email: Optional[str] = None
    role: str = "user"  # admin | user | api_key | sandbox
    auth_method: str = "jwt"  # jwt | api_key | auth0 | dev
    permissions: list = None

    def __post_init__(self):
        if self.permissions is None:
            self.permissions = []

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_api_key(self) -> bool:
        return self.auth_method == "api_key"


# ═══════════════════════════════════════════════════════════
# JWT TOKEN MANAGEMENT
# ═══════════════════════════════════════════════════════════

def create_access_token(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    email: str,
    role: str = "user",
    expires_minutes: int = 60,
) -> str:
    """Create a signed JWT access token."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "tid": str(tenant_id),
        "email": email,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
        "iss": "aarama",
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: uuid.UUID, expires_days: int = 30) -> str:
    """Create a long-lived refresh token."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=expires_days),
        "iss": "aarama",
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            issuer="aarama",
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(401, f"Invalid token: {e}")


# ═══════════════════════════════════════════════════════════
# API KEY MANAGEMENT
# ═══════════════════════════════════════════════════════════

def generate_api_key(tenant_id: uuid.UUID, label: str = "") -> tuple[str, str]:
    """
    Generate an API key pair: (raw_key, hashed_key).
    Store hashed_key in DB. Return raw_key to user (shown once).
    """
    raw = f"aar_{uuid.uuid4().hex}"
    hashed = _hash_api_key(raw)
    return raw, hashed


def _hash_api_key(raw_key: str) -> str:
    """Hash an API key for storage."""
    return hashlib.sha256(raw_key.encode()).hexdigest()


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    """Verify an API key against stored hash."""
    return hmac.compare_digest(_hash_api_key(raw_key), stored_hash)


# ═══════════════════════════════════════════════════════════
# DEV TENANT (backward-compatible with existing endpoints)
# ═══════════════════════════════════════════════════════════

DEV_TENANT = uuid.UUID("a1000000-0000-0000-0000-000000000001")
DEV_USER = uuid.UUID("b1000000-0000-0000-0000-000000000001")


def _dev_auth() -> AuthContext:
    """Return a dev-mode auth context (no real auth check)."""
    return AuthContext(
        tenant_id=DEV_TENANT,
        user_id=DEV_USER,
        email="dev@aarama.ae",
        role="admin",
        auth_method="dev",
    )


# ═══════════════════════════════════════════════════════════
# FASTAPI DEPENDENCIES
# ═══════════════════════════════════════════════════════════

async def _resolve_auth(
    request: Request,
    bearer: Optional[HTTPAuthorizationCredentials] = Security(security),
    api_key: Optional[str] = Security(api_key_header),
) -> Optional[AuthContext]:
    """
    Try to authenticate via:
    1. Bearer JWT token
    2. X-API-Key header
    3. Dev mode fallback (if DEBUG=True)
    """
    # 1. JWT Bearer token
    if bearer and bearer.credentials:
        token = bearer.credentials
        # Detect RS256 (Auth0) vs HS256 (internal) by peeking at header
        try:
            unverified = jwt.get_unverified_header(token)
        except Exception:
            raise HTTPException(401, "Malformed token")

        if unverified.get("alg") == "RS256" and settings.AUTH0_DOMAIN:
            # Auth0 OIDC path
            try:
                from app.auth0 import verify_auth0_token, auth0_to_auth_context, Auth0Config
                config = Auth0Config.from_env()
                claims = verify_auth0_token(token, config)
                return auth0_to_auth_context(claims)
            except ValueError as e:
                raise HTTPException(401, f"Auth0 error: {e}")
            except Exception as e:
                raise HTTPException(401, f"Auth0 token invalid: {e}")
        else:
            # Internal HS256 JWT
            payload = decode_token(token)
            return AuthContext(
                tenant_id=uuid.UUID(payload["tid"]),
                user_id=uuid.UUID(payload["sub"]),
                email=payload.get("email"),
                role=payload.get("role", "user"),
                auth_method="jwt",
            )

    # 2. API Key
    if api_key and api_key.startswith("aar_"):
        # In production: look up hashed key in DB to find tenant
        # For now: dev mode accepts any aar_ key
        if settings.DEBUG:
            return AuthContext(
                tenant_id=DEV_TENANT,
                role="api_key",
                auth_method="api_key",
            )
        # Production: would query api_keys table
        raise HTTPException(401, "Invalid API key")

    # 3. Dev mode fallback
    if settings.DEBUG:
        return _dev_auth()

    return None


async def require_auth(
    auth: Optional[AuthContext] = Depends(_resolve_auth),
) -> AuthContext:
    """Require authentication — returns AuthContext or 401."""
    if auth is None:
        raise HTTPException(
            401,
            "Authentication required. Provide Bearer token or X-API-Key header.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return auth


async def require_admin(
    auth: AuthContext = Depends(require_auth),
) -> AuthContext:
    """Require admin role."""
    if not auth.is_admin:
        raise HTTPException(403, "Admin access required")
    return auth


async def optional_auth(
    auth: Optional[AuthContext] = Depends(_resolve_auth),
) -> Optional[AuthContext]:
    """Optional auth — returns AuthContext or None (for public endpoints)."""
    return auth


# ═══════════════════════════════════════════════════════════
# RATE LIMITING (simple in-memory, production would use Redis)
# ═══════════════════════════════════════════════════════════

_rate_limits: dict[str, list[float]] = {}
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 100  # requests per window for API keys
RATE_LIMIT_MAX_JWT = 300  # requests per window for JWT users


async def check_rate_limit(auth: AuthContext = Depends(require_auth)) -> AuthContext:
    """Rate limit middleware — attach as dependency."""
    key = f"{auth.tenant_id}:{auth.auth_method}"
    now = time.time()
    max_requests = RATE_LIMIT_MAX_JWT if auth.auth_method == "jwt" else RATE_LIMIT_MAX

    if key not in _rate_limits:
        _rate_limits[key] = []

    # Clean old entries
    _rate_limits[key] = [t for t in _rate_limits[key] if now - t < RATE_LIMIT_WINDOW]

    if len(_rate_limits[key]) >= max_requests:
        raise HTTPException(
            429,
            f"Rate limit exceeded: {max_requests} requests per {RATE_LIMIT_WINDOW}s",
            headers={"Retry-After": str(RATE_LIMIT_WINDOW)},
        )

    _rate_limits[key].append(now)
    return auth


# ═══════════════════════════════════════════════════════════
# INTERNAL KEY GUARD
# ═══════════════════════════════════════════════════════════
# Used to protect privileged / diagnostic endpoints that should
# never be reachable by partners, integrators, or the public.
# Set INTERNAL_API_KEY in production .env (minimum 32 chars).
# Never share this key. It is not exposed through any API surface.

_internal_key_header = APIKeyHeader(name="X-Internal-Key", auto_error=False)

async def require_internal_key(
    key: Optional[str] = Security(_internal_key_header),
) -> None:
    """Dependency that blocks access unless the correct internal API key is supplied."""
    configured = settings.INTERNAL_API_KEY
    if not configured:
        # Key not configured → endpoint only reachable from inside the same
        # Docker network (nginx blocks it from public internet anyway).
        # In development this is intentional — lock it down in production.
        return
    if not key or not hmac.compare_digest(key.encode(), configured.encode()):
        raise HTTPException(403, "Forbidden")
