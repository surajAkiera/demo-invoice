"""
Aarama E-Invoicing — Bulk CSV/Excel Upload Service
Parses CSV/TSV/Excel files into InvoiceData objects for validation.

Column mapping supports:
  - Aarama standard format (exact column names)
  - Flexible aliases (e.g. "Inv No" → invoice_number)
  - Auto-detection of common ERP export formats
"""
import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Optional


# ═══════════════════════════════════════════════════════════
# COLUMN MAPPINGS — flexible aliases for common ERP exports
# ═══════════════════════════════════════════════════════════

COLUMN_ALIASES = {
    # Invoice header
    "invoice_number": ["invoice_number", "inv_no", "inv_num", "invoice_no", "invoice_id",
                       "invoice number", "document number", "doc_no", "number"],
    "issue_date": ["issue_date", "invoice_date", "date", "inv_date", "doc_date"],
    "due_date": ["due_date", "payment_date", "pay_date"],
    "type_code": ["type_code", "doc_type", "document_type", "invoice_type", "type"],
    "currency_code": ["currency_code", "currency", "curr", "ccy"],

    # Seller
    "seller_name": ["seller_name", "supplier_name", "vendor_name", "supplier", "vendor",
                     "seller", "from_name", "company_name"],
    "seller_vat_id": ["seller_vat_id", "seller_trn", "supplier_trn", "vendor_trn",
                       "seller_tax_id", "supplier_vat", "trn"],
    "seller_address_line1": ["seller_address", "seller_street", "seller_address_line1",
                              "supplier_address", "from_address"],
    "seller_city": ["seller_city", "supplier_city", "from_city"],
    "seller_emirate": ["seller_emirate", "seller_subdivision", "seller_state",
                        "supplier_emirate"],
    "seller_country": ["seller_country", "supplier_country", "from_country"],
    "seller_endpoint": ["seller_endpoint", "seller_peppol_id"],
    "seller_endpoint_scheme": ["seller_endpoint_scheme", "seller_eas"],

    # Buyer
    "buyer_name": ["buyer_name", "customer_name", "client_name", "buyer", "customer",
                    "to_name", "bill_to"],
    "buyer_vat_id": ["buyer_vat_id", "buyer_trn", "customer_trn", "client_trn",
                      "buyer_tax_id", "customer_vat"],
    "buyer_address_line1": ["buyer_address", "buyer_street", "buyer_address_line1",
                             "customer_address", "to_address"],
    "buyer_city": ["buyer_city", "customer_city", "to_city"],
    "buyer_emirate": ["buyer_emirate", "buyer_subdivision", "buyer_state",
                       "customer_emirate"],
    "buyer_country": ["buyer_country", "customer_country", "to_country"],
    "buyer_endpoint": ["buyer_endpoint", "buyer_peppol_id"],
    "buyer_endpoint_scheme": ["buyer_endpoint_scheme", "buyer_eas"],

    # Amounts
    "sum_line_net": ["sum_line_net", "subtotal", "net_total", "total_net",
                      "line_total", "net_amount", "taxable_amount"],
    "total_vat": ["total_vat", "vat_amount", "tax_amount", "total_tax", "vat"],
    "total_excl_vat": ["total_excl_vat", "total_before_vat", "total_excl",
                        "amount_excl_vat", "pre_tax_total"],
    "total_incl_vat": ["total_incl_vat", "total_with_vat", "total_incl",
                        "amount_incl_vat", "grand_total", "total_amount", "total"],
    "amount_due": ["amount_due", "balance_due", "payable", "amount_payable"],
    "payment_means_code": ["payment_means_code", "payment_method", "pay_method"],

    # Line items (for single-line CSV format)
    "item_name": ["item_name", "item", "product", "description", "service",
                   "item_description", "line_description"],
    "item_description": ["item_description", "item_desc", "line_desc", "details"],
    "quantity": ["quantity", "qty", "units", "count"],
    "unit_code": ["unit_code", "uom", "unit", "unit_of_measure"],
    "unit_price": ["unit_price", "price", "rate", "net_price", "unit_rate"],
    "line_net_amount": ["line_net_amount", "line_total", "line_amount", "line_net",
                         "amount"],
    "vat_category": ["vat_category", "vat_cat", "tax_category", "vat_code"],
    "vat_rate": ["vat_rate", "tax_rate", "vat_pct", "tax_pct", "vat_%"],
}


def _normalize_header(h: str) -> str:
    """Normalize a column header for matching."""
    return re.sub(r"[^a-z0-9]", "_", h.strip().lower()).strip("_")


def _build_column_map(headers: list[str]) -> dict[str, int]:
    """Map standard field names → column indices from CSV headers."""
    normalized = [_normalize_header(h) for h in headers]
    col_map = {}

    for field_name, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            norm_alias = _normalize_header(alias)
            if norm_alias in normalized:
                col_map[field_name] = normalized.index(norm_alias)
                break

    return col_map


def _get(row: list[str], col_map: dict, field_name: str, default: str = "") -> str:
    """Safely get a value from a row by field name."""
    idx = col_map.get(field_name)
    if idx is None or idx >= len(row):
        return default
    val = row[idx].strip()
    return val if val else default


def _parse_decimal(val: str) -> Optional[Decimal]:
    """Parse a string to Decimal, handling common formats."""
    if not val:
        return None
    cleaned = val.replace(",", "").replace(" ", "").strip()
    # Remove currency symbols
    cleaned = re.sub(r"^(AED|USD|EUR|GBP|SAR)\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*(AED|USD|EUR|GBP|SAR)$", "", cleaned, flags=re.IGNORECASE)
    try:
        return Decimal(cleaned)
    except (InvalidOperation, ValueError):
        return None


def _parse_date(val: str) -> Optional[date]:
    """Parse a date string in common formats."""
    if not val:
        return None
    for fmt in ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d",
                "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%Y%m%d"]:
        try:
            return datetime.strptime(val.strip(), fmt).date()
        except ValueError:
            continue
    return None


# ═══════════════════════════════════════════════════════════
# RESULT TYPES
# ═══════════════════════════════════════════════════════════

@dataclass
class RowError:
    """Error in a specific CSV row."""
    row_number: int
    field: str
    message: str
    value: str = ""


@dataclass
class ParsedInvoice:
    """An invoice parsed from CSV, ready for validation."""
    row_number: int
    data: dict  # Compatible with SandboxValidationRequest
    errors: list[RowError] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


@dataclass
class BulkParseResult:
    """Result of parsing a CSV/Excel file."""
    total_rows: int = 0
    parsed: int = 0
    errors: int = 0
    warnings: int = 0
    invoices: list[ParsedInvoice] = field(default_factory=list)
    row_errors: list[RowError] = field(default_factory=list)
    detected_columns: list[str] = field(default_factory=list)
    unmapped_columns: list[str] = field(default_factory=list)


# ═══════════════════════════════════════════════════════════
# PARSER
# ═══════════════════════════════════════════════════════════

def parse_csv(content: str, delimiter: str = ",") -> BulkParseResult:
    """
    Parse CSV content into invoice data for validation.

    Supports two modes:
    1. One-row-per-invoice: Each row has all header + line data
    2. Multi-row-per-invoice: Multiple rows with same invoice_number
       are grouped as line items

    Args:
        content: CSV string content
        delimiter: Column delimiter (default comma, also supports tab)

    Returns:
        BulkParseResult with parsed invoices and any errors
    """
    result = BulkParseResult()
    reader = csv.reader(io.StringIO(content), delimiter=delimiter)

    # Read headers
    try:
        headers = next(reader)
    except StopIteration:
        result.row_errors.append(RowError(0, "file", "Empty file — no headers found"))
        return result

    col_map = _build_column_map(headers)
    result.detected_columns = [f for f in col_map]

    # Track unmapped columns
    mapped_indices = set(col_map.values())
    result.unmapped_columns = [h for i, h in enumerate(headers) if i not in mapped_indices and h.strip()]

    if "invoice_number" not in col_map:
        result.row_errors.append(RowError(0, "headers",
            "Required column 'invoice_number' not found. "
            f"Available: {', '.join(h for h in headers if h.strip())}"))
        return result

    # Parse rows, group by invoice number
    invoice_groups: dict[str, list[tuple[int, list[str]]]] = {}
    row_num = 1

    for row in reader:
        row_num += 1
        if not any(cell.strip() for cell in row):
            continue  # Skip blank rows

        inv_num = _get(row, col_map, "invoice_number")
        if not inv_num:
            result.row_errors.append(RowError(row_num, "invoice_number", "Missing invoice number"))
            result.errors += 1
            continue

        if inv_num not in invoice_groups:
            invoice_groups[inv_num] = []
        invoice_groups[inv_num].append((row_num, row))

    result.total_rows = row_num - 1

    # Convert groups to invoices
    for inv_num, rows in invoice_groups.items():
        parsed = _rows_to_invoice(inv_num, rows, col_map)
        result.invoices.append(parsed)
        if parsed.is_valid:
            result.parsed += 1
        else:
            result.errors += 1
            result.row_errors.extend(parsed.errors)
        result.warnings += len(parsed.warnings)

    return result


def _rows_to_invoice(inv_num: str, rows: list[tuple[int, list[str]]],
                     col_map: dict) -> ParsedInvoice:
    """Convert one or more CSV rows into a single invoice dict."""
    first_row_num, first_row = rows[0]
    errors = []
    warnings = []

    # ── Header fields (from first row) ──
    issue_date = _parse_date(_get(first_row, col_map, "issue_date"))
    if not issue_date:
        errors.append(RowError(first_row_num, "issue_date", "Missing or invalid date",
                               _get(first_row, col_map, "issue_date")))

    type_code = _get(first_row, col_map, "type_code", "380")
    if type_code not in ("380", "381", "383", "389", "81"):
        warnings.append(f"Row {first_row_num}: Unknown type_code '{type_code}', defaulting to 380")
        type_code = "380"

    currency = _get(first_row, col_map, "currency_code", "AED")
    seller_name = _get(first_row, col_map, "seller_name")
    if not seller_name:
        errors.append(RowError(first_row_num, "seller_name", "Missing seller name"))

    buyer_name = _get(first_row, col_map, "buyer_name")
    if not buyer_name:
        errors.append(RowError(first_row_num, "buyer_name", "Missing buyer name"))

    # ── Build line items ──
    lines = []
    running_line_net = Decimal("0")

    for line_idx, (rn, row) in enumerate(rows):
        item_name = _get(row, col_map, "item_name")
        if not item_name and len(rows) > 1:
            # Multi-row mode: skip rows without item names
            continue
        if not item_name:
            item_name = f"Line item {line_idx + 1}"

        qty = _parse_decimal(_get(row, col_map, "quantity")) or Decimal("1")
        price = _parse_decimal(_get(row, col_map, "unit_price"))
        line_net = _parse_decimal(_get(row, col_map, "line_net_amount"))

        if price is None and line_net is None:
            errors.append(RowError(rn, "unit_price/line_net_amount",
                                   "At least unit_price or line_net_amount required"))
            continue

        if line_net is None and price is not None:
            line_net = qty * price
        if price is None and line_net is not None:
            price = line_net / qty if qty else line_net

        running_line_net += line_net

        vat_cat = _get(row, col_map, "vat_category", "S")
        vat_rate = _parse_decimal(_get(row, col_map, "vat_rate"))
        if vat_rate is None:
            vat_rate = Decimal("5") if vat_cat == "S" else Decimal("0")

        uom = _get(row, col_map, "unit_code", "EA")
        item_desc = _get(row, col_map, "item_description") or item_name

        lines.append({
            "line_id": str(line_idx + 1),
            "quantity": str(qty),
            "quantity_uom": uom,
            "line_net_amount": str(line_net),
            "item": {"name": item_name, "description": item_desc},
            "price": {"net_price": str(price), "base_quantity": "1", "gross_price": str(price)},
            "vat_info": {"vat_category_code": vat_cat, "vat_rate": str(vat_rate)},
        })

    if not lines:
        errors.append(RowError(first_row_num, "lines", "No valid line items found"))

    # ── Totals (use CSV values or calculate) ──
    sum_line_net = _parse_decimal(_get(first_row, col_map, "sum_line_net")) or running_line_net
    total_vat = _parse_decimal(_get(first_row, col_map, "total_vat"))
    total_excl = _parse_decimal(_get(first_row, col_map, "total_excl_vat"))
    total_incl = _parse_decimal(_get(first_row, col_map, "total_incl_vat"))
    amount_due = _parse_decimal(_get(first_row, col_map, "amount_due"))

    # Auto-calculate missing totals
    if total_vat is None:
        # Estimate VAT from lines
        estimated_vat = Decimal("0")
        for ln in lines:
            ln_net = Decimal(ln["line_net_amount"])
            ln_rate = Decimal(ln["vat_info"]["vat_rate"])
            estimated_vat += (ln_net * ln_rate / Decimal("100")).quantize(Decimal("0.01"))
        total_vat = estimated_vat
        warnings.append(f"Row {first_row_num}: total_vat not provided, calculated as {total_vat}")

    if total_excl is None:
        total_excl = sum_line_net
    if total_incl is None:
        total_incl = total_excl + total_vat
    if amount_due is None:
        amount_due = total_incl

    # ── Build address objects ──
    def _build_addr(prefix):
        line1 = _get(first_row, col_map, f"{prefix}_address_line1")
        city = _get(first_row, col_map, f"{prefix}_city")
        emirate = _get(first_row, col_map, f"{prefix}_emirate")
        country = _get(first_row, col_map, f"{prefix}_country", "AE")
        if line1 or city:
            return {"line1": line1 or city, "city": city or line1,
                    "subdivision": emirate, "country_code": country}
        return None

    # ── Assemble invoice dict ──
    data = {
        "invoice_number": inv_num,
        "issue_date": str(issue_date) if issue_date else "",
        "type_code": type_code,
        "currency_code": currency,
        "seller_name": seller_name,
        "seller_vat_id": _get(first_row, col_map, "seller_vat_id"),
        "seller_legal_id": _get(first_row, col_map, "seller_vat_id"),
        "seller_endpoint": _get(first_row, col_map, "seller_endpoint") or _get(first_row, col_map, "seller_vat_id"),
        "seller_endpoint_scheme": _get(first_row, col_map, "seller_endpoint_scheme", "0235"),
        "buyer_name": buyer_name,
        "buyer_vat_id": _get(first_row, col_map, "buyer_vat_id"),
        "buyer_endpoint": _get(first_row, col_map, "buyer_endpoint") or _get(first_row, col_map, "buyer_vat_id"),
        "buyer_endpoint_scheme": _get(first_row, col_map, "buyer_endpoint_scheme", "0235"),
        "sum_line_net": str(sum_line_net),
        "total_vat": str(total_vat),
        "total_excl_vat": str(total_excl),
        "total_incl_vat": str(total_incl),
        "amount_due": str(amount_due),
        "payment_means_code": _get(first_row, col_map, "payment_means_code", "30"),
        "lines": lines,
    }

    due = _parse_date(_get(first_row, col_map, "due_date"))
    if due:
        data["due_date"] = str(due)

    seller_addr = _build_addr("seller")
    if seller_addr:
        data["seller_address"] = seller_addr

    buyer_addr = _build_addr("buyer")
    if buyer_addr:
        data["buyer_address"] = buyer_addr

    return ParsedInvoice(row_number=first_row_num, data=data, errors=errors, warnings=warnings)


# ═══════════════════════════════════════════════════════════
# CONVENIENCE: Generate CSV template
# ═══════════════════════════════════════════════════════════

TEMPLATE_HEADERS = [
    "invoice_number", "issue_date", "due_date", "type_code", "currency_code",
    "seller_name", "seller_trn", "seller_address", "seller_city", "seller_emirate",
    "buyer_name", "buyer_trn", "buyer_address", "buyer_city", "buyer_emirate",
    "item_name", "item_description", "quantity", "unit_code", "unit_price",
    "line_net_amount", "vat_category", "vat_rate",
    "subtotal", "total_vat", "total_incl_vat", "amount_due",
    "payment_means_code",
]

TEMPLATE_SAMPLE = [
    "INV-2026-001", "2026-02-23", "2026-03-25", "380", "AED",
    "Aarama Ventures LLP", "100234567890003", "Office 301 Al Quoz", "Dubai", "DXB",
    "Acme Trading LLC", "100987654321003", "Tower A Khalifa City", "Abu Dhabi", "AUH",
    "Cloud Hosting", "Monthly hosting Feb 2026", "10", "EA", "100.00",
    "1000.00", "S", "5",
    "1000.00", "50.00", "1050.00", "1050.00",
    "30",
]


def generate_template_csv() -> str:
    """Generate a sample CSV template for bulk upload."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(TEMPLATE_HEADERS)
    writer.writerow(TEMPLATE_SAMPLE)
    # Second sample: credit note
    writer.writerow([
        "CN-2026-001", "2026-02-24", "", "381", "AED",
        "Aarama Ventures LLP", "100234567890003", "Office 301 Al Quoz", "Dubai", "DXB",
        "Acme Trading LLC", "100987654321003", "Tower A Khalifa City", "Abu Dhabi", "AUH",
        "Hosting Credit", "Overcharge correction", "1", "EA", "200.00",
        "200.00", "S", "5",
        "200.00", "10.00", "210.00", "210.00",
        "30",
    ])
    return out.getvalue()
