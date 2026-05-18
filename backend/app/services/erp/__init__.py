"""
Aarama E-Invoicing — ERP Connector Base
Abstract interface + shared types for all ERP integrations.

Every connector implements:
  - authenticate() → establish connection
  - fetch_invoices() → pull invoices from ERP
  - push_status() → update ERP with validation/submission status
  - map_invoice() → ERP format → Aarama InvoiceData
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Optional
import re


# ═══════════════════════════════════════════════════════════
# ENUMS & TYPES
# ═══════════════════════════════════════════════════════════

class ERPProvider(Enum):
    ZOHO_BOOKS = "zoho_books"
    TALLY_PRIME = "tally_prime"
    SAP_B1 = "sap_b1"
    QUICKBOOKS = "quickbooks"
    XERO = "xero"
    GENERIC_REST = "generic_rest"
    GENERIC_CSV = "generic_csv"


class SyncDirection(Enum):
    PULL = "pull"       # ERP → Aarama
    PUSH = "push"       # Aarama → ERP
    BIDIRECTIONAL = "bidirectional"


class SyncStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PARTIAL = "partial"       # Some invoices failed
    FAILED = "failed"
    RATE_LIMITED = "rate_limited"


class InvoiceStatus(Enum):
    FETCHED = "fetched"
    MAPPED = "mapped"
    VALIDATED = "validated"
    SUBMITTED = "submitted"
    FAILED = "failed"
    SKIPPED = "skipped"


# ═══════════════════════════════════════════════════════════
# DATA CONTRACTS
# ═══════════════════════════════════════════════════════════

@dataclass
class ERPCredentials:
    """Credentials for ERP connection. Stored encrypted in DB."""
    provider: ERPProvider
    tenant_id: str
    # OAuth
    client_id: str = ""
    client_secret: str = ""
    access_token: str = ""
    refresh_token: str = ""
    token_expires_at: Optional[datetime] = None
    # API Key
    api_key: str = ""
    api_secret: str = ""
    # Connection
    base_url: str = ""
    organization_id: str = ""
    # Tally-specific
    tally_host: str = "localhost"
    tally_port: int = 9000
    company_name: str = ""


@dataclass
class ERPInvoice:
    """Raw invoice data as received from ERP, before mapping."""
    erp_id: str                      # ID in the ERP system
    erp_number: str                  # Invoice number in ERP
    raw_data: dict                   # Full ERP response
    provider: ERPProvider
    fetched_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: InvoiceStatus = InvoiceStatus.FETCHED


@dataclass
class MappedField:
    """A single mapped field with provenance tracking."""
    aarama_field: str       # Target field name
    value: Any              # Mapped value
    erp_field: str          # Source field in ERP
    confidence: float = 1.0 # 0-1, lower for inferred/guessed values
    note: str = ""          # Mapping note (e.g., "Inferred from line items")


@dataclass
class MappingResult:
    """Result of mapping an ERP invoice to Aarama format."""
    erp_id: str
    erp_number: str
    invoice_data: dict              # SandboxValidationRequest-compatible dict
    fields: list[MappedField] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    @property
    def low_confidence_fields(self) -> list[MappedField]:
        return [f for f in self.fields if f.confidence < 0.8]


@dataclass
class SyncResult:
    """Result of a sync operation."""
    provider: ERPProvider
    direction: SyncDirection
    status: SyncStatus
    total: int = 0
    fetched: int = 0
    mapped: int = 0
    validated: int = 0
    errors: int = 0
    skipped: int = 0
    invoices: list[MappingResult] = field(default_factory=list)
    error_details: list[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    duration_seconds: float = 0.0

    def complete(self):
        self.completed_at = datetime.now(timezone.utc)
        self.duration_seconds = (self.completed_at - self.started_at).total_seconds()


@dataclass
class FieldMapping:
    """Custom field mapping override (user-configurable)."""
    erp_field: str          # Field path in ERP data (dot notation)
    aarama_field: str       # Target Aarama field
    transform: str = ""     # Optional transform: "trim", "uppercase", "date:DD/MM/YYYY"
    default_value: str = "" # Default if ERP field is empty


# ═══════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════

def safe_decimal(val: Any, default: str = "0") -> Decimal:
    """Safely convert any value to Decimal."""
    if val is None:
        return Decimal(default)
    if isinstance(val, Decimal):
        return val
    s = str(val).replace(",", "").strip()
    s = re.sub(r"^[A-Z]{3}\s*", "", s)  # Strip currency prefix
    try:
        return Decimal(s)
    except (InvalidOperation, ValueError):
        return Decimal(default)


def safe_str(val: Any, default: str = "") -> str:
    """Safely convert to stripped string."""
    if val is None:
        return default
    return str(val).strip() or default


def safe_date(val: Any) -> Optional[str]:
    """Convert to ISO date string."""
    if val is None:
        return None
    if isinstance(val, date):
        return val.isoformat()
    if isinstance(val, datetime):
        return val.date().isoformat()
    s = str(val).strip()
    for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%SZ", "%d-%m-%Y"]:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return s if s else None


def get_nested(data: dict, path: str, default: Any = None) -> Any:
    """Get a value from nested dict using dot notation: 'address.city'."""
    keys = path.split(".")
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, default)
        elif isinstance(current, list) and key.isdigit():
            idx = int(key)
            current = current[idx] if idx < len(current) else default
        else:
            return default
    return current


# ═══════════════════════════════════════════════════════════
# ABSTRACT BASE CONNECTOR
# ═══════════════════════════════════════════════════════════

class ERPConnector(ABC):
    """Abstract base class for all ERP connectors."""

    provider: ERPProvider
    credentials: ERPCredentials
    custom_mappings: list[FieldMapping]

    def __init__(self, credentials: ERPCredentials,
                 custom_mappings: list[FieldMapping] = None):
        self.credentials = credentials
        self.provider = credentials.provider
        self.custom_mappings = custom_mappings or []

    @abstractmethod
    def authenticate(self) -> bool:
        """Establish/refresh connection. Returns True if successful."""
        ...

    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        """Test connectivity. Returns (success, message)."""
        ...

    @abstractmethod
    def fetch_invoices(self, since: Optional[date] = None,
                       invoice_ids: list[str] = None,
                       limit: int = 100) -> list[ERPInvoice]:
        """Fetch invoices from ERP."""
        ...

    @abstractmethod
    def map_invoice(self, erp_invoice: ERPInvoice) -> MappingResult:
        """Map ERP invoice to Aarama format."""
        ...

    @abstractmethod
    def push_status(self, erp_id: str, status: str,
                    validation_result: dict = None) -> bool:
        """Update invoice status in ERP after validation/submission."""
        ...

    def sync(self, since: Optional[date] = None,
             limit: int = 100) -> SyncResult:
        """Full sync: fetch → map → return results for validation."""
        result = SyncResult(
            provider=self.provider,
            direction=SyncDirection.PULL,
            status=SyncStatus.IN_PROGRESS,
        )

        # Authenticate
        if not self.authenticate():
            result.status = SyncStatus.FAILED
            result.error_details.append("Authentication failed")
            result.complete()
            return result

        # Fetch
        try:
            erp_invoices = self.fetch_invoices(since=since, limit=limit)
            result.total = len(erp_invoices)
            result.fetched = len(erp_invoices)
        except Exception as e:
            result.status = SyncStatus.FAILED
            result.error_details.append(f"Fetch failed: {e}")
            result.complete()
            return result

        # Map
        for erp_inv in erp_invoices:
            try:
                mapped = self.map_invoice(erp_inv)
                result.invoices.append(mapped)
                if mapped.is_valid:
                    result.mapped += 1
                else:
                    result.errors += 1
                    result.error_details.extend(
                        [f"{erp_inv.erp_number}: {e}" for e in mapped.errors]
                    )
            except Exception as e:
                result.errors += 1
                result.error_details.append(f"{erp_inv.erp_number}: Mapping error: {e}")

        result.status = (SyncStatus.COMPLETED if result.errors == 0
                         else SyncStatus.PARTIAL if result.mapped > 0
                         else SyncStatus.FAILED)
        result.complete()
        return result

    def _apply_custom_mappings(self, raw_data: dict,
                               invoice_data: dict) -> list[MappedField]:
        """Apply user-configured field mapping overrides."""
        applied = []
        for mapping in self.custom_mappings:
            val = get_nested(raw_data, mapping.erp_field)
            if val is None and mapping.default_value:
                val = mapping.default_value
            if val is not None:
                # Apply transform
                if mapping.transform == "trim":
                    val = str(val).strip()
                elif mapping.transform == "uppercase":
                    val = str(val).upper()
                elif mapping.transform.startswith("date:"):
                    val = safe_date(val)

                # Set in invoice_data using dot notation
                keys = mapping.aarama_field.split(".")
                target = invoice_data
                for k in keys[:-1]:
                    target = target.setdefault(k, {})
                target[keys[-1]] = str(val) if val is not None else ""

                applied.append(MappedField(
                    aarama_field=mapping.aarama_field,
                    value=val,
                    erp_field=mapping.erp_field,
                    confidence=0.9,
                    note="Custom mapping",
                ))
        return applied
