"""
Aarama E-Invoicing — Rate Limiting Middleware
═════════════════════════════════════════════
Redis-backed sliding window rate limiter with API key and IP-based limits.

Architecture:
  1. Extract API key from X-API-Key header (or Authorization: Bearer aar_...)
  2. If API key present:
     - SHA-256 hash → look up in DB (with TTL cache)
     - Enforce per-key rate_limit from api_keys table
     - Inject tenant_id + key_id into request.state
  3. If no API key:
     - IP-based rate limiting (configurable default)
  4. Public/sandbox routes bypass rate limiting entirely
  5. Returns 429 with Retry-After header when limit exceeded

Redis key format:
  rl:{key_hash}:{window_ts}  — per-API-key window
  rl:ip:{client_ip}:{window_ts} — per-IP window

Dependencies:
  - redis.asyncio (async Redis client)
  - FastAPI Starlette middleware
"""
import hashlib
import time
from datetime import datetime, timezone
from typing import Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

try:
    import redis.asyncio as aioredis
except ImportError:
    aioredis = None

try:
    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import AsyncSession
except ImportError:
    select = None


# ═══════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════

class RateLimitConfig:
    """Rate limiting configuration."""

    def __init__(
        self,
        redis_url: str = "redis://redis:6379/0",
        default_rpm: int = 60,           # requests per minute for unauthenticated
        api_key_default_rpm: int = 100,   # default for API keys without explicit limit
        window_seconds: int = 60,         # sliding window size
        burst_multiplier: float = 1.5,    # allow burst up to 1.5x limit
        enabled: bool = True,
        exempt_paths: list[str] = None,
        trusted_proxies: list[str] = None,
    ):
        self.redis_url = redis_url
        self.default_rpm = default_rpm
        self.api_key_default_rpm = api_key_default_rpm
        self.window_seconds = window_seconds
        self.burst_multiplier = burst_multiplier
        self.enabled = enabled
        self.exempt_paths = exempt_paths or [
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/v1/platform/status",
            "/api/v1/invoices/validate/sandbox",
            "/api/v1/invoices/engine/info",
        ]
        self.trusted_proxies = trusted_proxies or ["127.0.0.1", "10.0.0.0/8", "172.16.0.0/12"]


# ═══════════════════════════════════════════════════════════
# API KEY CACHE (in-memory TTL cache)
# ═══════════════════════════════════════════════════════════

class _KeyCache:
    """Simple TTL cache for API key lookups to avoid DB hits on every request."""

    def __init__(self, ttl: int = 300):  # 5 min TTL
        self._cache: dict[str, tuple[dict, float]] = {}
        self._ttl = ttl

    def get(self, key_hash: str) -> Optional[dict]:
        entry = self._cache.get(key_hash)
        if entry and time.time() - entry[1] < self._ttl:
            return entry[0]
        if entry:
            del self._cache[key_hash]
        return None

    def set(self, key_hash: str, data: dict):
        self._cache[key_hash] = (data, time.time())
        # Evict old entries if cache grows too large
        if len(self._cache) > 10000:
            cutoff = time.time() - self._ttl
            self._cache = {k: v for k, v in self._cache.items() if v[1] > cutoff}

    def invalidate(self, key_hash: str):
        self._cache.pop(key_hash, None)


_key_cache = _KeyCache()


# ═══════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════

def _hash_key(raw_key: str) -> str:
    """SHA-256 hash of raw API key."""
    return hashlib.sha256(raw_key.encode()).hexdigest()


def _extract_api_key(request: Request) -> Optional[str]:
    """Extract API key from request headers."""
    # Header: X-API-Key
    key = request.headers.get("x-api-key")
    if key:
        return key.strip()

    # Authorization: Bearer aar_xxxx
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer aar_"):
        return auth.split(" ", 1)[1].strip()

    # Query param (for webhooks): ?api_key=aar_xxxx
    key = request.query_params.get("api_key")
    if key and key.startswith("aar_"):
        return key.strip()

    return None


def _client_ip(request: Request) -> str:
    """Get client IP, respecting X-Forwarded-For behind proxies."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        # First IP in chain is the original client
        return forwarded.split(",")[0].strip()
    xff = request.headers.get("x-real-ip")
    if xff:
        return xff.strip()
    return request.client.host if request.client else "unknown"


def _is_exempt(path: str, exempt_paths: list[str]) -> bool:
    """Check if path is exempt from rate limiting."""
    for ep in exempt_paths:
        if path == ep or path.startswith(ep + "/"):
            return True
    # Sandbox endpoints are always exempt
    if "/sandbox" in path or "/engine/info" in path:
        return True
    return False


# ═══════════════════════════════════════════════════════════
# REDIS RATE LIMITER
# ═══════════════════════════════════════════════════════════

class _RedisRateLimiter:
    """Sliding window rate limiter backed by Redis."""

    def __init__(self, redis_url: str, window_seconds: int = 60):
        self._redis = None
        self._redis_url = redis_url
        self._window = window_seconds
        self._available = False

    async def _ensure_connected(self):
        if self._redis is None and aioredis:
            try:
                self._redis = aioredis.from_url(
                    self._redis_url,
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
                await self._redis.ping()
                self._available = True
            except Exception:
                self._redis = None
                self._available = False

    async def check(self, key: str, limit: int) -> tuple[bool, int, int]:
        """
        Check rate limit for a key.
        Returns: (allowed: bool, remaining: int, retry_after: int)
        """
        await self._ensure_connected()

        if not self._available:
            # Redis unavailable → fail open (allow request)
            return True, limit, 0

        now = time.time()
        window_start = now - self._window
        redis_key = f"rl:{key}:{int(now // self._window)}"

        try:
            pipe = self._redis.pipeline()
            # Remove expired entries
            pipe.zremrangebyscore(f"rl:{key}", 0, window_start)
            # Count current window
            pipe.zcard(f"rl:{key}")
            # Add this request
            pipe.zadd(f"rl:{key}", {f"{now}": now})
            # Set TTL on the sorted set
            pipe.expire(f"rl:{key}", self._window + 10)
            results = await pipe.execute()

            current_count = results[1]
            remaining = max(0, limit - current_count - 1)

            if current_count >= limit:
                # Over limit — calculate retry-after
                # Get oldest entry to know when window slides
                oldest = await self._redis.zrange(f"rl:{key}", 0, 0, withscores=True)
                if oldest:
                    retry_after = max(1, int(oldest[0][1] + self._window - now))
                else:
                    retry_after = self._window
                # Remove the entry we just added (shouldn't count)
                await self._redis.zrem(f"rl:{key}", f"{now}")
                return False, 0, retry_after

            return True, remaining, 0

        except Exception:
            # Redis error → fail open
            return True, limit, 0

    async def close(self):
        if self._redis:
            await self._redis.close()


# ═══════════════════════════════════════════════════════════
# IN-MEMORY FALLBACK (when Redis is unavailable)
# ═══════════════════════════════════════════════════════════

class _InMemoryRateLimiter:
    """Simple in-memory sliding window fallback (single-instance only)."""

    def __init__(self, window_seconds: int = 60):
        self._window = window_seconds
        self._buckets: dict[str, list[float]] = {}

    async def check(self, key: str, limit: int) -> tuple[bool, int, int]:
        now = time.time()
        cutoff = now - self._window

        if key not in self._buckets:
            self._buckets[key] = []

        # Remove expired
        self._buckets[key] = [t for t in self._buckets[key] if t > cutoff]

        current = len(self._buckets[key])
        if current >= limit:
            retry_after = max(1, int(self._buckets[key][0] + self._window - now))
            return False, 0, retry_after

        self._buckets[key].append(now)
        remaining = limit - current - 1

        # Periodic cleanup
        if len(self._buckets) > 50000:
            self._buckets = {
                k: [t for t in v if t > cutoff]
                for k, v in self._buckets.items()
                if any(t > cutoff for t in v)
            }

        return True, remaining, 0

    async def close(self):
        pass


# ═══════════════════════════════════════════════════════════
# MIDDLEWARE
# ═══════════════════════════════════════════════════════════

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for rate limiting.

    Usage in main.py:
        from app.middleware.rate_limit import RateLimitMiddleware, RateLimitConfig
        app.add_middleware(RateLimitMiddleware, config=RateLimitConfig(redis_url=settings.REDIS_URL))
    """

    def __init__(self, app, config: RateLimitConfig = None):
        super().__init__(app)
        self.config = config or RateLimitConfig()

        if aioredis and self.config.enabled:
            self._limiter = _RedisRateLimiter(
                self.config.redis_url,
                self.config.window_seconds,
            )
        else:
            self._limiter = _InMemoryRateLimiter(self.config.window_seconds)

        self._db_session_factory = None

    async def dispatch(self, request: Request, call_next):
        # Lazy-load DB session factory from app state
        if self._db_session_factory is None:
            self._db_session_factory = getattr(request.app.state, "db_session_factory", None)
        # Skip if disabled
        if not self.config.enabled:
            return await call_next(request)

        # Skip exempt paths
        if _is_exempt(request.url.path, self.config.exempt_paths):
            return await call_next(request)

        # Extract API key
        raw_key = _extract_api_key(request)
        limit = self.config.default_rpm
        limiter_key = f"ip:{_client_ip(request)}"

        if raw_key:
            key_hash = _hash_key(raw_key)
            key_data = await self._resolve_api_key(key_hash)

            if key_data is None:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid API key"},
                    headers={"WWW-Authenticate": "ApiKey"},
                )

            if not key_data.get("is_active", False):
                return JSONResponse(
                    status_code=403,
                    content={"detail": "API key revoked or inactive"},
                )

            # Check expiry
            expires = key_data.get("expires_at")
            if expires and datetime.now(timezone.utc) > expires:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "API key expired"},
                )

            limit = key_data.get("rate_limit", self.config.api_key_default_rpm)
            limiter_key = f"key:{key_hash[:16]}"

            # Inject into request state for downstream handlers
            request.state.api_key_id = key_data.get("id")
            request.state.tenant_id = key_data.get("tenant_id")
            request.state.api_key_scopes = key_data.get("scopes", {"all": True})

        # Check rate limit
        allowed, remaining, retry_after = await self._limiter.check(
            limiter_key, int(limit * self.config.burst_multiplier)
        )

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded",
                    "limit": limit,
                    "window_seconds": self.config.window_seconds,
                    "retry_after": retry_after,
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + retry_after),
                },
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(
            int(time.time()) + self.config.window_seconds
        )

        return response

    async def _resolve_api_key(self, key_hash: str) -> Optional[dict]:
        """Look up API key from cache or database."""
        # Check cache first
        cached = _key_cache.get(key_hash)
        if cached is not None:
            return cached

        # DB lookup
        if self._db_session_factory and select:
            try:
                from app.models.models import APIKey
                async with self._db_session_factory() as session:
                    result = await session.execute(
                        select(APIKey).where(APIKey.key_hash == key_hash)
                    )
                    key_obj = result.scalar_one_or_none()

                    if key_obj is None:
                        # Cache negative result briefly (60s)
                        _key_cache.set(key_hash, {})
                        return None

                    data = {
                        "id": str(key_obj.id),
                        "tenant_id": str(key_obj.tenant_id),
                        "rate_limit": key_obj.rate_limit,
                        "is_active": key_obj.is_active,
                        "scopes": key_obj.scopes,
                        "expires_at": key_obj.expires_at,
                    }
                    _key_cache.set(key_hash, data)

                    # Update last_used
                    key_obj.usage_count = (key_obj.usage_count or 0) + 1
                    key_obj.last_used_at = datetime.now(timezone.utc)
                    await session.commit()

                    return data

            except Exception:
                # DB error → allow request but don't cache
                return {"is_active": True, "rate_limit": self.config.api_key_default_rpm,
                        "scopes": {"all": True}}

        # No DB available → accept any key with default limits
        return {"is_active": True, "rate_limit": self.config.api_key_default_rpm,
                "scopes": {"all": True}}


# ═══════════════════════════════════════════════════════════
# SCOPE CHECKER (dependency for routes)
# ═══════════════════════════════════════════════════════════

class ScopeChecker:
    """
    FastAPI dependency to verify API key scopes on specific routes.

    Usage:
        from app.middleware.rate_limit import require_scope
        @router.post("/invoices", dependencies=[Depends(require_scope("invoices:write"))])
    """

    def __init__(self, required_scope: str):
        self.required_scope = required_scope

    async def __call__(self, request: Request):
        scopes = getattr(request.state, "api_key_scopes", {"all": True})

        # "all" scope grants everything
        if scopes.get("all"):
            return True

        # Check specific scope
        if not scopes.get(self.required_scope):
            return JSONResponse(
                status_code=403,
                content={"detail": f"Insufficient scope. Required: {self.required_scope}"},
            )
        return True


def require_scope(scope: str) -> ScopeChecker:
    """Create a scope checker dependency."""
    return ScopeChecker(scope)
