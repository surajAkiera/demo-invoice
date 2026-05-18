"""
Aarama E-Invoicing — Observability Service
═══════════════════════════════════════════
Production instrumentation: metrics, logging, error tracking.

Components:
  1. Prometheus Metrics   — request latency, status codes, business KPIs
  2. Structured Logging   — JSON format, correlation IDs, tenant context
  3. Sentry Integration   — Error capture with tenant/user context
  4. Request Middleware    — Auto-instruments every HTTP request

Config (env vars):
  SENTRY_DSN            — Sentry project DSN (empty = disabled)
  AARAMA_ENV            — environment tag (development/staging/production)
  LOG_LEVEL             — DEBUG/INFO/WARNING/ERROR (default: INFO)
  LOG_FORMAT            — json/text (default: json in production)
  METRICS_ENABLED       — true/false (default: true)
"""

import json
import logging
import os
from app.config import get_settings

settings = get_settings()
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

# ═══════════════════════════════════════════════════════════
# CONTEXT VARS — per-request correlation
# ═══════════════════════════════════════════════════════════

request_id_var: ContextVar[str] = ContextVar("request_id", default="")
tenant_id_var: ContextVar[str] = ContextVar("tenant_id", default="")
user_id_var: ContextVar[str] = ContextVar("user_id", default="")


# ═══════════════════════════════════════════════════════════
# 1. STRUCTURED LOGGING
# ═══════════════════════════════════════════════════════════


class JsonFormatter(logging.Formatter):
    """JSON log formatter with correlation IDs and tenant context."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(""),
            "tenant_id": tenant_id_var.get(""),
            "user_id": user_id_var.get(""),
        }

        # Add source location for errors
        if record.levelno >= logging.WARNING:
            log_entry["source"] = {
                "file": record.pathname,
                "line": record.lineno,
                "function": record.funcName,
            }

        # Add exception info
        if record.exc_info and record.exc_info[1]:
            log_entry["exception"] = {
                "type": type(record.exc_info[1]).__name__,
                "message": str(record.exc_info[1]),
            }

        # Add extra fields
        for key in (
            "duration_ms",
            "status_code",
            "method",
            "path",
            "metric",
            "count",
            "tenant",
            "invoice_id",
        ):
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)

        return json.dumps(log_entry, default=str)


def setup_logging():
    """Configure structured logging for the application."""
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    log_format = os.getenv("LOG_FORMAT", "")
    env = os.getenv("AARAMA_ENV", "development")

    # Auto-select format: JSON in production, text in dev
    use_json = log_format == "json" or (not log_format and env != "development")

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level, logging.INFO))

    # Clear existing handlers
    root_logger.handlers.clear()

    handler = logging.StreamHandler()
    if use_json:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)-8s [%(name)s] %(message)s "
                "{rid=%(request_id)s tid=%(tenant_id)s}",
                defaults={"request_id": "", "tenant_id": ""},
            )
        )
    root_logger.addHandler(handler)

    # Quiet noisy loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    logging.info(
        f"Logging configured: level={log_level} format={'json' if use_json else 'text'} env={env}"
    )


# ═══════════════════════════════════════════════════════════
# 2. PROMETHEUS METRICS
# ═══════════════════════════════════════════════════════════


class MetricsCollector:
    """Lightweight Prometheus-compatible metrics collector.
    Avoids heavy prometheus_client dependency — generates /metrics text directly.
    """

    def __init__(self):
        self.enabled = os.getenv("METRICS_ENABLED", "true").lower() == "true"
        self._counters: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = {}
        self._gauges: dict[str, float] = {}

    def inc(self, name: str, labels: dict = None, value: float = 1):
        """Increment a counter."""
        if not self.enabled:
            return
        key = self._key(name, labels)
        self._counters[key] = self._counters.get(key, 0) + value

    def observe(self, name: str, value: float, labels: dict = None):
        """Record a histogram observation (e.g., latency)."""
        if not self.enabled:
            return
        key = self._key(name, labels)
        if key not in self._histograms:
            self._histograms[key] = []
        self._histograms[key].append(value)
        # Cap stored observations to prevent memory leak
        if len(self._histograms[key]) > 10000:
            self._histograms[key] = self._histograms[key][-5000:]

    def set_gauge(self, name: str, value: float, labels: dict = None):
        """Set a gauge value."""
        if not self.enabled:
            return
        key = self._key(name, labels)
        self._gauges[key] = value

    def _key(self, name: str, labels: dict = None) -> str:
        if not labels:
            return name
        lbl = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
        return f"{name}{{{lbl}}}"

    def render_prometheus(self) -> str:
        """Render all metrics in Prometheus text exposition format."""
        lines = [
            "# Aarama E-Invoicing Platform Metrics",
            f"# Generated at {datetime.now(timezone.utc).isoformat()}",
            "",
        ]

        # Counters
        rendered_names = set()
        for key, value in sorted(self._counters.items()):
            name = key.split("{")[0]
            if name not in rendered_names:
                lines.append(f"# HELP {name} Counter metric")
                lines.append(f"# TYPE {name} counter")
                rendered_names.add(name)
            lines.append(f"{key} {value}")

        lines.append("")

        # Histograms — emit sum and count
        rendered_names.clear()
        for key, values in sorted(self._histograms.items()):
            name = key.split("{")[0]
            if name not in rendered_names:
                lines.append(f"# HELP {name} Histogram metric")
                lines.append(f"# TYPE {name} histogram")
                rendered_names.add(name)
            count = len(values)
            total = sum(values)
            lines.append(f"{key}_count {count}")
            lines.append(f"{key}_sum {total:.4f}")
            # Buckets
            for bucket in [0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]:
                bucket_count = sum(1 for v in values if v <= bucket)
                lines.append(f'{key}_bucket{{le="{bucket}"}} {bucket_count}')
            lines.append(f'{key}_bucket{{le="+Inf"}} {count}')

        lines.append("")

        # Gauges
        rendered_names.clear()
        for key, value in sorted(self._gauges.items()):
            name = key.split("{")[0]
            if name not in rendered_names:
                lines.append(f"# HELP {name} Gauge metric")
                lines.append(f"# TYPE {name} gauge")
                rendered_names.add(name)
            lines.append(f"{key} {value}")

        return "\n".join(lines) + "\n"


# Global metrics instance
metrics = MetricsCollector()


# Pre-defined metric names
HTTP_REQUESTS_TOTAL = "aarama_http_requests_total"
HTTP_REQUEST_DURATION = "aarama_http_request_duration_seconds"
INVOICES_VALIDATED = "aarama_invoices_validated_total"
INVOICES_SUBMITTED = "aarama_invoices_submitted_total"
AI_RESOLVES = "aarama_ai_resolves_total"
VALIDATION_FAILURES = "aarama_validation_failures_total"
ACTIVE_TENANTS = "aarama_active_tenants"
API_ERRORS = "aarama_api_errors_total"


# ═══════════════════════════════════════════════════════════
# 3. SENTRY INTEGRATION
# ═══════════════════════════════════════════════════════════

_sentry_initialized = False


def setup_sentry():
    """Initialize Sentry error tracking."""
    global _sentry_initialized
    dsn = os.getenv("SENTRY_DSN", "")
    if not dsn:
        logging.info("Sentry: disabled (no SENTRY_DSN)")
        return

    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
        from sentry_sdk.integrations.logging import LoggingIntegration

        sentry_sdk.init(
            dsn=dsn,
            environment=os.getenv("AARAMA_ENV", "development"),
            release=f"aarama@{getattr(settings, 'APP_VERSION', 'unknown')}",
            traces_sample_rate=float(os.getenv("SENTRY_TRACES_RATE", "0.1")),
            profiles_sample_rate=float(os.getenv("SENTRY_PROFILES_RATE", "0.1")),
            integrations=[
                FastApiIntegration(transaction_style="endpoint"),
                SqlalchemyIntegration(),
                LoggingIntegration(level=logging.WARNING, event_level=logging.ERROR),
            ],
            before_send=_sentry_before_send,
        )
        _sentry_initialized = True
        logging.info(
            f"Sentry: initialized (env={os.getenv('AARAMA_ENV', 'development')})"
        )
    except ImportError:
        logging.warning("Sentry: sentry-sdk not installed, skipping")
    except Exception as e:
        logging.error(f"Sentry: init failed: {e}")


def _sentry_before_send(event, hint):
    """Add tenant context to Sentry events."""
    tid = tenant_id_var.get("")
    uid = user_id_var.get("")
    rid = request_id_var.get("")
    if tid:
        event.setdefault("tags", {})["tenant_id"] = tid
    if uid:
        event.setdefault("user", {})["id"] = uid
    if rid:
        event.setdefault("tags", {})["request_id"] = rid
    return event


def capture_exception(exc: Exception, extra: dict = None):
    """Capture an exception to Sentry with context."""
    if not _sentry_initialized:
        return
    try:
        import sentry_sdk

        with sentry_sdk.push_scope() as scope:
            scope.set_tag("tenant_id", tenant_id_var.get(""))
            scope.set_tag("request_id", request_id_var.get(""))
            if extra:
                for k, v in extra.items():
                    scope.set_extra(k, v)
            sentry_sdk.capture_exception(exc)
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════
# 4. REQUEST MIDDLEWARE
# ═══════════════════════════════════════════════════════════


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """
    Instruments every HTTP request:
    - Assigns request ID (X-Request-ID header)
    - Extracts tenant from JWT
    - Records Prometheus metrics
    - Structured log entry on completion
    - Sentry breadcrumb
    """

    async def dispatch(self, request: Request, call_next):
        # Assign request ID
        rid = request.headers.get("X-Request-ID", uuid.uuid4().hex[:16])
        request_id_var.set(rid)

        # Extract tenant from Authorization header (quick peek, no full verify)
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                import base64

                token_parts = auth_header[7:].split(".")
                if len(token_parts) >= 2:
                    payload = json.loads(
                        base64.urlsafe_b64decode(token_parts[1] + "==")
                    )
                    tenant_id_var.set(payload.get("tid", ""))
                    user_id_var.set(payload.get("sub", ""))
            except Exception:
                pass

        start = time.perf_counter()
        status_code = 500

        try:
            response: Response = await call_next(request)
            status_code = response.status_code

            # Add correlation headers
            response.headers["X-Request-ID"] = rid
            response.headers["X-Aarama-Version"] = getattr(
                settings, "APP_VERSION", "unknown"
            )

            return response
        except Exception as exc:
            capture_exception(exc)
            raise
        finally:
            duration = time.perf_counter() - start
            method = request.method
            path = request.url.path

            # Skip metrics endpoint to avoid recursion
            if path != "/metrics":
                # Prometheus metrics
                labels = {
                    "method": method,
                    "path": _normalize_path(path),
                    "status": str(status_code),
                }
                metrics.inc(HTTP_REQUESTS_TOTAL, labels)
                metrics.observe(
                    HTTP_REQUEST_DURATION,
                    duration,
                    {"method": method, "path": _normalize_path(path)},
                )

                if status_code >= 400:
                    metrics.inc(
                        API_ERRORS, {"method": method, "status": str(status_code)}
                    )

                # Structured log
                logger = logging.getLogger("aarama.http")
                log_level = logging.WARNING if status_code >= 400 else logging.INFO
                logger.log(
                    log_level,
                    f"{method} {path} → {status_code} ({duration*1000:.1f}ms)",
                    extra={
                        "duration_ms": round(duration * 1000, 1),
                        "status_code": status_code,
                        "method": method,
                        "path": path,
                    },
                )


def _normalize_path(path: str) -> str:
    """Normalize path for metrics labels (collapse UUIDs)."""
    import re

    # Replace UUIDs with :id
    path = re.sub(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", ":id", path
    )
    # Replace numeric IDs
    path = re.sub(r"/\d+(?=/|$)", "/:id", path)
    return path


# ═══════════════════════════════════════════════════════════
# 5. METRICS ENDPOINT (mount on FastAPI app)
# ═══════════════════════════════════════════════════════════


def create_metrics_endpoint(app):
    """Register GET /metrics endpoint for Prometheus scraping."""
    from fastapi.responses import PlainTextResponse

    @app.get("/metrics", include_in_schema=False)
    async def prometheus_metrics():
        return PlainTextResponse(
            content=metrics.render_prometheus(),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    # NOTE: /health endpoint is registered in app/main.py (the full version
    # with database / celery / ai_resolver checks). Don't register a stub
    # here — it shadows the real one and breaks the verification curl checks
    # documented in DEPLOY.md § 6.


# ═══════════════════════════════════════════════════════════
# BUSINESS METRIC HELPERS
# ═══════════════════════════════════════════════════════════


def record_validation(tenant_id: str, passed: bool, rule_count: int):
    """Record an invoice validation event."""
    metrics.inc(
        INVOICES_VALIDATED,
        {"tenant": tenant_id, "result": "pass" if passed else "fail"},
    )
    if not passed:
        metrics.inc(VALIDATION_FAILURES, {"tenant": tenant_id})


def record_submission(tenant_id: str, asp: str, status: str):
    """Record an ASP submission event."""
    metrics.inc(INVOICES_SUBMITTED, {"tenant": tenant_id, "asp": asp, "status": status})


def record_ai_resolve(tenant_id: str, provider: str, success: bool):
    """Record an AI resolution attempt."""
    metrics.inc(
        AI_RESOLVES,
        {
            "tenant": tenant_id,
            "provider": provider,
            "result": "success" if success else "fail",
        },
    )


# ═══════════════════════════════════════════════════════════
# INIT — call from app startup
# ═══════════════════════════════════════════════════════════


def init_observability(app=None):
    """Initialize all observability components. Call from main.py startup."""
    setup_logging()
    setup_sentry()
    if app:
        app.add_middleware(ObservabilityMiddleware)
        create_metrics_endpoint(app)
    logging.info("Observability initialized: logging + metrics + sentry + middleware")
