"""
Aarama E-Invoicing — Auth API Endpoints
════════════════════════════════════════
POST /auth/login      — Email/password → JWT access + refresh tokens
POST /auth/signup     — Create tenant + admin user → auto-login
POST /auth/refresh    — Refresh token → new access token
GET  /auth/me         — Current user profile from JWT
POST /auth/logout     — Invalidate refresh token (placeholder)
"""

import uuid
import hashlib
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import (
    AuthContext,
    require_auth,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.models import Tenant, User, AuditLog

logger = logging.getLogger("aarama.auth.api")

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ─── Schemas ───


class LoginRequest(BaseModel):
    email: str
    password: str


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str
    trn: str = ""


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 3600
    user: dict


class UserProfile(BaseModel):
    id: str
    tenant_id: str
    email: str
    name: str
    role: str
    plan: str
    tenant_name: str


# ─── Helpers ───


def _hash_password(password: str) -> str:
    """SHA-256 password hash. Production: use bcrypt/argon2."""
    return hashlib.sha256(password.encode()).hexdigest()


def _verify_password(password: str, stored_hash: str) -> bool:
    return _hash_password(password) == stored_hash


def _user_dict(user: User, tenant: Tenant) -> dict:
    return {
        "id": str(user.id),
        "tenant_id": str(user.tenant_id),
        "email": user.email,
        "name": user.full_name or "",
        "role": user.role,
        "plan": tenant.plan if tenant else "trial",
        "tenant_name": tenant.name if tenant else "",
    }


# ─── LOGIN ───


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate with email + password, return JWT tokens."""
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not user.password_hash:
        raise HTTPException(401, "Invalid email or password")

    if not _verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")

    if not user.is_active:
        raise HTTPException(403, "Account disabled")

    # Get tenant
    tenant_result = await db.execute(select(Tenant).where(Tenant.id == user.tenant_id))
    tenant = tenant_result.scalar_one_or_none()

    if tenant and not tenant.is_active:
        raise HTTPException(403, "Tenant account suspended")

    # Issue tokens
    access = create_access_token(
        tenant_id=user.tenant_id,
        user_id=user.id,
        email=user.email,
        role=user.role,
    )
    refresh = create_refresh_token(user.id)

    # Update last login
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()

    logger.info(f"Login: {user.email} tenant={user.tenant_id}")

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        user=_user_dict(user, tenant),
    )


# ─── SIGNUP ───


@router.post("/signup", response_model=TokenResponse, status_code=201)
async def signup(body: SignupRequest, db: AsyncSession = Depends(get_db)):
    """Create a new tenant + admin user, return JWT tokens."""
    # Check duplicate email
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(409, "Email already registered")

    # Check duplicate TRN
    if body.trn:
        existing_trn = await db.execute(select(Tenant).where(Tenant.trn == body.trn))
        if existing_trn.scalar_one_or_none():
            raise HTTPException(409, "TRN already registered")

    # Provision tenant via billing service
    from app.services.billing import provision_tenant, ProvisionRequest

    try:
        result = await provision_tenant(
            ProvisionRequest(
                name=body.name,
                email=body.email,
                trn=body.trn
                or f"000{uuid.uuid4().hex[:12]}",  # Temp TRN if not provided
                plan="trial",
            ),
            db,
        )
    except Exception as e:
        logger.error(f"Provisioning failed: {e}")
        raise HTTPException(500, f"Account creation failed: {e}")

    # Set password on the created user
    user_result = await db.execute(
        select(User).where(User.id == uuid.UUID(result["user_id"]))
    )
    user = user_result.scalar_one()
    user.password_hash = _hash_password(body.password)
    await db.commit()

    # Get tenant for response
    tenant_result = await db.execute(
        select(Tenant).where(Tenant.id == uuid.UUID(result["tenant_id"]))
    )
    tenant = tenant_result.scalar_one()

    # Issue tokens
    access = create_access_token(
        tenant_id=user.tenant_id,
        user_id=user.id,
        email=user.email,
        role=user.role,
    )
    refresh = create_refresh_token(user.id)

    logger.info(f"Signup: {body.email} tenant={result['tenant_id']}")

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        user=_user_dict(user, tenant),
    )


# ─── REFRESH ───


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Exchange refresh token for new access token."""
    try:
        payload = decode_token(body.refresh_token)
    except HTTPException:
        raise HTTPException(401, "Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise HTTPException(401, "Not a refresh token")

    user_id = uuid.UUID(payload["sub"])
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(401, "User not found or disabled")

    tenant_result = await db.execute(select(Tenant).where(Tenant.id == user.tenant_id))
    tenant = tenant_result.scalar_one_or_none()

    access = create_access_token(
        tenant_id=user.tenant_id,
        user_id=user.id,
        email=user.email,
        role=user.role,
    )
    new_refresh = create_refresh_token(user.id)

    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        user=_user_dict(user, tenant),
    )


# ─── ME ───


@router.get("/me")
async def get_me(
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Get current authenticated user profile."""
    if not auth.user_id:
        return {
            "id": None,
            "tenant_id": str(auth.tenant_id),
            "email": auth.email or "",
            "name": "",
            "role": auth.role,
            "plan": "unknown",
            "tenant_name": "",
            "auth_method": auth.auth_method,
        }

    result = await db.execute(select(User).where(User.id == auth.user_id))
    user = result.scalar_one_or_none()

    tenant_result = await db.execute(select(Tenant).where(Tenant.id == auth.tenant_id))
    tenant = tenant_result.scalar_one_or_none()

    if not user:
        raise HTTPException(404, "User not found")

    return {
        **_user_dict(user, tenant),
        "auth_method": auth.auth_method,
        "permissions": auth.permissions,
    }


# ─── LOGOUT (placeholder) ───


@router.post("/logout")
async def logout(auth: AuthContext = Depends(require_auth)):
    """Logout — client should discard tokens. Server-side revocation is TODO."""
    return {"status": "logged_out"}
