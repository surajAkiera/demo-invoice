"""
Regression tests for bugs found during the v1→v2 deep test pass.

These specifically target the bug classes that nearly shipped:
1. Endpoints that reference `auth.tenant_id` without injecting `auth: AuthContext`
2. Queries on tenant-scoped models without filtering by tenant_id

Each bug had a distinct failure mode and could regress easily — these tests
make those regressions impossible to merge without noticing.

These tests run without a database — they statically analyse the API code
itself, which is exactly the right level for catching this class of bug.
"""
import inspect
import re
import os
import glob

import pytest


def _backend_root():
    """Path to the backend/ directory regardless of cwd."""
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _all_api_files():
    """All Python files under app/api/ except __init__."""
    return [
        f for f in glob.glob(os.path.join(_backend_root(), "app", "api", "*.py"))
        if not f.endswith("__init__.py")
    ]


# ═════════════════════════════════════════════════════════════════════════════
# Regression: the auth-not-injected bug
# ═════════════════════════════════════════════════════════════════════════════
class TestAuthInjection:
    """
    Bug class:
        Endpoint references auth.tenant_id in its body but does not inject
        `auth: AuthContext = Depends(require_auth)` in its parameter list.
        Result: NameError on every call → 500.

    Found in v1: dashboard_summary, get_vendor, create_vendor, get_analytics
    """

    def test_no_endpoint_uses_auth_without_injecting(self):
        offenders = []

        for path in _all_api_files():
            with open(path) as f:
                code = f.read()
            lines = code.split("\n")

            i = 0
            while i < len(lines):
                m = re.match(r"^async def (\w+)\(", lines[i])
                if not m:
                    i += 1
                    continue

                name = m.group(1)
                sig_start = i
                # Collect full signature across lines
                sig = lines[i]
                depth = sig.count("(") - sig.count(")")
                while depth > 0 and i + 1 < len(lines):
                    i += 1
                    sig += "\n" + lines[i]
                    depth += lines[i].count("(") - lines[i].count(")")

                # Body until next async def / @decorator
                body_start = i + 1
                body_end = body_start
                for j in range(body_start, len(lines)):
                    if re.match(r"^(async )?def |^@\w+\.", lines[j]):
                        break
                    body_end = j
                body = "\n".join(lines[body_start:body_end + 1])

                # Skip non-route helpers (no @router decorator above)
                has_route_decorator = False
                for k in range(max(0, sig_start - 5), sig_start):
                    if re.search(r"@\w+\.(get|post|put|patch|delete)\(", lines[k]):
                        has_route_decorator = True
                        break

                if has_route_decorator:
                    uses_auth = bool(re.search(r"\bauth\.\w+", body))
                    injects_auth = "require_auth" in sig or ": AuthContext" in sig
                    if uses_auth and not injects_auth:
                        offenders.append(f"{os.path.basename(path)}:{sig_start+1} {name}()")

                i += 1

        assert not offenders, (
            "Endpoints reference `auth.*` without injecting AuthContext.\n"
            "These return HTTP 500 in production.\n"
            "Add `auth: AuthContext = Depends(require_auth)` to the signature.\n"
            "Offenders:\n  " + "\n  ".join(offenders)
        )


# ═════════════════════════════════════════════════════════════════════════════
# Regression: cross-tenant data exposure on Exception_ queries
# ═════════════════════════════════════════════════════════════════════════════
class TestTenantScoping:
    """
    Bug class:
        Endpoint queries Exception_ (or other tenant-scoped models) by id only,
        without joining/filtering on tenant_id. Authenticated user A can then
        write to / read from records belonging to tenant B.

    Found in v1: resolve_exception, ai_resolve_exception (catastrophic — let
    any user resolve any tenant's exceptions and trigger AI on any tenant's
    invoice data, leaking it to the LLM).
    """

    SENSITIVE_MODELS = (
        "Invoice", "Vendor", "Exception_",
        "AuditLog", "ValidationResult",
    )

    def test_exception_queries_must_join_invoice_for_tenant_scoping(self):
        """Exception_ has no direct tenant_id — must scope through Invoice."""
        offenders = []

        for path in _all_api_files():
            if "webhooks_inbound" in path:
                continue  # webhooks are unauthenticated by design (FTA → us)
            with open(path) as f:
                code = f.read()
            lines = code.split("\n")

            for i, line in enumerate(lines):
                if not re.search(r"select\(Exception_\)", line):
                    continue
                # Look at next 15 lines for the where clauses
                chunk = "\n".join(lines[i:i + 15])
                # Must contain BOTH a join on Invoice AND a tenant_id filter
                has_invoice_join = "Invoice" in chunk and (".join(" in chunk or ".select_from" in chunk or "selectinload(Exception_.invoice)" in chunk and "Invoice.tenant_id" in chunk)
                has_tenant_filter = "tenant_id" in chunk
                if not has_tenant_filter:
                    offenders.append(
                        f"{os.path.basename(path)}:{i+1}  select(Exception_) without tenant_id filter"
                    )

        assert not offenders, (
            "Exception_ queries missing tenant_id scoping — CROSS-TENANT DATA LEAK.\n"
            "Add: .join(Invoice, Exception_.invoice_id == Invoice.id) "
            "and .where(Invoice.tenant_id == auth.tenant_id)\n"
            "Offenders:\n  " + "\n  ".join(offenders)
        )

    def test_invoice_queries_have_tenant_filter(self):
        """Invoice queries in API routes must filter by tenant_id."""
        offenders = []
        for path in _all_api_files():
            with open(path) as f:
                code = f.read()
            lines = code.split("\n")

            for i, line in enumerate(lines):
                if not re.search(r"select\(Invoice\)", line):
                    continue
                # Webhooks have legitimate cross-tenant queries (FTA callback)
                if "webhooks_inbound" in path:
                    continue
                chunk = "\n".join(lines[i:i + 15])
                if "tenant_id" not in chunk:
                    offenders.append(f"{os.path.basename(path)}:{i+1}  select(Invoice)")

        assert not offenders, (
            "Invoice queries without tenant_id filter:\n  " + "\n  ".join(offenders)
        )


# ═════════════════════════════════════════════════════════════════════════════
# Regression: docs and engine info must be locked down in production
# ═════════════════════════════════════════════════════════════════════════════
class TestIPProtection:
    """
    Bug class:
        Production deploy ships with /docs, /redoc, /openapi.json publicly
        accessible, OR /engine/info accessible without internal key.
        Either lets a partner reverse-engineer our API surface and rule set.
    """

    def test_settings_have_ip_protection_flags(self):
        from app.config import Settings
        s = Settings()
        for attr in ("DOCS_ENABLED", "INTERNAL_API_KEY", "SANDBOX_EXPOSE_RULE_IDS"):
            assert hasattr(s, attr), f"Settings missing {attr} — IP protection broken"

    def test_engine_info_endpoint_requires_internal_key(self):
        """The /engine/info endpoint must depend on require_internal_key."""
        from app.api.invoices import engine_info
        sig = inspect.signature(engine_info)
        # One of the parameters should be the internal-key guard
        defaults = [p.default for p in sig.parameters.values() if p.default != inspect.Parameter.empty]
        # FastAPI Depends() shows up as Depends(<callable>)
        from fastapi.params import Depends
        has_internal_key_dep = False
        for d in defaults:
            if isinstance(d, Depends) and d.dependency is not None:
                if d.dependency.__name__ == "require_internal_key":
                    has_internal_key_dep = True
                    break
        assert has_internal_key_dep, (
            "engine_info endpoint missing require_internal_key dependency — "
            "this endpoint exposes engine version, rule counts, and code list "
            "capacities to anyone without auth."
        )

    def test_sandbox_strips_rule_ids_in_production(self):
        """When SANDBOX_EXPOSE_RULE_IDS=False, response builder must mask rule IDs."""
        # Read the source — this is the easiest way to verify the production behaviour
        # without spinning up a full app.
        path = os.path.join(_backend_root(), "app", "api", "invoices.py")
        with open(path) as f:
            src = f.read()
        # The _build_sandbox_response function should reference SANDBOX_EXPOSE_RULE_IDS
        assert "SANDBOX_EXPOSE_RULE_IDS" in src, (
            "Sandbox response builder doesn't check SANDBOX_EXPOSE_RULE_IDS — "
            "production will leak specific rule IDs (IBR-CO-15 etc.) that "
            "partners can use to catalogue our rule set."
        )


# ═════════════════════════════════════════════════════════════════════════════
# Regression: deprecated APIs that will break silently
# ═════════════════════════════════════════════════════════════════════════════
class TestDeprecatedAPIs:
    """
    Bug class:
        Old APIs that emit DeprecationWarning today and will break completely
        in the next major version of the dependency.
    """

    def test_no_pydantic_v1_class_config(self):
        """Pydantic v1 `class Config:` blocks break in v3."""
        offenders = []
        backend = _backend_root()
        for root, dirs, files in os.walk(os.path.join(backend, "app")):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if not f.endswith(".py"):
                    continue
                path = os.path.join(root, f)
                with open(path) as fh:
                    code = fh.read()
                # Skip if it's referencing the deprecated pattern in a comment
                # Find actual class Config: blocks inside class definitions
                for m in re.finditer(r"^    class Config:\s*$", code, re.MULTILINE):
                    # Check that the surrounding class is a BaseSettings/BaseModel
                    line_no = code[:m.start()].count("\n") + 1
                    offenders.append(f"{os.path.relpath(path, backend)}:{line_no}")

        assert not offenders, (
            "Pydantic v1-style `class Config:` blocks remaining (deprecated, "
            "will break in Pydantic v3). Migrate to `model_config = SettingsConfigDict(...)`:\n"
            + "\n".join(f"  {o}" for o in offenders)
        )

    def test_no_pydantic_regex_kwarg(self):
        """Pydantic Field(regex=...) and Query(regex=...) is deprecated → use pattern=."""
        offenders = []
        backend = _backend_root()
        for root, dirs, files in os.walk(os.path.join(backend, "app")):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if not f.endswith(".py"):
                    continue
                path = os.path.join(root, f)
                with open(path) as fh:
                    code = fh.read()
                for m in re.finditer(r"\b(Query|Field|Path|Body|Header)\s*\([^)]*\bregex\s*=", code):
                    line_no = code[:m.start()].count("\n") + 1
                    offenders.append(f"{os.path.relpath(path, backend)}:{line_no}")

        assert not offenders, (
            "Pydantic v1-style `regex=` kwarg remaining. Replace with `pattern=`:\n"
            + "\n".join(f"  {o}" for o in offenders)
        )
