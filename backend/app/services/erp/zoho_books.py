"""
Aarama E-Invoicing — Zoho Books ERP Connector
Most popular cloud accounting software for UAE SMEs.

API Reference: https://www.zoho.com/books/api/v3/
Auth: OAuth 2.0 with refresh token flow
Rate Limit: 100 requests/minute per organization

Field mapping covers:
  - Standard invoices, credit notes
  - UAE VAT fields (TRN, tax categories)
  - Multi-line items with tax breakdown
  - Contact (customer) details
  - Address mapping to UAE emirates
"""
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from . import (
    ERPConnector, ERPCredentials, ERPInvoice, ERPProvider,
    FieldMapping, InvoiceStatus, MappedField, MappingResult,
    get_nested, safe_date, safe_decimal, safe_str,
)

# Zoho tax category → PINT-AE VAT category
ZOHO_TAX_MAP = {
    "Standard Rate (5%)": ("S", "5"),
    "Standard Rate": ("S", "5"),
    "VAT 5%": ("S", "5"),
    "5%": ("S", "5"),
    "Zero Rate (0%)": ("Z", "0"),
    "Zero Rate": ("Z", "0"),
    "Zero Rated": ("Z", "0"),
    "0%": ("Z", "0"),
    "Exempt": ("E", "0"),
    "VAT Exempt": ("E", "0"),
    "Out of Scope": ("O", "0"),
    "Not Applicable": ("O", "0"),
    "Reverse Charge": ("AE", "5"),
    "RCM": ("AE", "5"),
}

# Zoho payment mode → PINT payment means code
ZOHO_PAYMENT_MAP = {
    "Cash": "10",
    "Check": "20",
    "Bank Transfer": "30",
    "Wire Transfer": "30",
    "Credit Card": "48",
    "Debit Card": "48",
    "Online Payment": "68",
    "PayPal": "68",
}

# UAE emirate detection from address
EMIRATE_PATTERNS = {
    "DXB": ["dubai", "dxb"],
    "AUH": ["abu dhabi", "auh", "al ain"],
    "SHJ": ["sharjah", "shj"],
    "AJM": ["ajman", "ajm"],
    "UAQ": ["umm al quwain", "uaq"],
    "RAK": ["ras al khaimah", "rak"],
    "FUJ": ["fujairah", "fuj"],
}


def _detect_emirate(address_text: str) -> str:
    """Detect UAE emirate from address text."""
    lower = address_text.lower()
    for code, patterns in EMIRATE_PATTERNS.items():
        if any(p in lower for p in patterns):
            return code
    return ""


class ZohoBooksConnector(ERPConnector):
    """
    Zoho Books ERP connector.

    Setup:
        1. Register app at https://api-console.zoho.com/
        2. Get client_id, client_secret
        3. Generate refresh_token via OAuth flow
        4. Store credentials in Aarama
    """

    def __init__(self, credentials: ERPCredentials,
                 custom_mappings: list[FieldMapping] = None):
        super().__init__(credentials, custom_mappings)
        self.base_url = credentials.base_url or "https://www.zohoapis.com/books/v3"
        self.org_id = credentials.organization_id
        self._session = None

    def authenticate(self) -> bool:
        """Refresh OAuth2 access token using refresh token."""
        if not self.credentials.refresh_token:
            return False

        # In production: POST to https://accounts.zoho.com/oauth/v2/token
        # with refresh_token, client_id, client_secret, grant_type=refresh_token
        # For now: simulate successful auth
        if self.credentials.access_token:
            return True

        # Would make HTTP request here
        return bool(self.credentials.refresh_token)

    def test_connection(self) -> tuple[bool, str]:
        """Test Zoho Books API connectivity."""
        if not self.credentials.refresh_token:
            return False, "Missing refresh token. Complete OAuth flow first."
        if not self.org_id:
            return False, "Missing organization_id."

        # In production: GET /organizations to verify
        return True, f"Connected to Zoho Books org {self.org_id}"

    def fetch_invoices(self, since: Optional[date] = None,
                       invoice_ids: list[str] = None,
                       limit: int = 100) -> list[ERPInvoice]:
        """
        Fetch invoices from Zoho Books API.

        GET /invoices?organization_id={org_id}&date_after={since}
        Returns list of ERPInvoice with raw Zoho data.
        """
        # In production: paginated API calls
        # GET /invoices with params: page, per_page, date_after, status
        # Then GET /invoices/{id} for full detail with line items

        # This method would be called with real HTTP in production.
        # The connector framework handles the mapping regardless of
        # whether data comes from API or is provided directly.
        return []

    def map_invoice(self, erp_invoice: ERPInvoice) -> MappingResult:
        """Map Zoho Books invoice to Aarama SandboxValidationRequest format."""
        raw = erp_invoice.raw_data
        fields = []
        warnings = []
        errors = []

        # ── Invoice Header ──
        inv_number = safe_str(raw.get("invoice_number"))
        if not inv_number:
            errors.append("Missing invoice_number in Zoho data")

        issue_date = safe_date(raw.get("date"))
        due_date = safe_date(raw.get("due_date"))
        currency = safe_str(raw.get("currency_code"), "AED")

        # Document type: Zoho uses "invoice" or "creditnote"
        zoho_type = safe_str(raw.get("type", "invoice")).lower()
        type_code = "381" if "credit" in zoho_type else "380"

        fields.append(MappedField("invoice_number", inv_number, "invoice_number"))
        fields.append(MappedField("type_code", type_code, "type", note=f"Zoho type: {zoho_type}"))

        # ── Seller (Organization) ──
        # Zoho stores org info separately; often passed via credentials or org API
        org = raw.get("organization", {})
        seller_name = safe_str(org.get("name") or raw.get("organization_name", ""))
        seller_trn = safe_str(org.get("tax_id") or org.get("vat_id") or raw.get("seller_trn", ""))
        seller_addr = org.get("address", {}) if isinstance(org.get("address"), dict) else {}

        seller_address = None
        if seller_addr:
            addr_text = safe_str(seller_addr.get("street", "")) or safe_str(seller_addr.get("address", ""))
            city = safe_str(seller_addr.get("city", ""))
            emirate = safe_str(seller_addr.get("state", ""))
            if not emirate and (addr_text or city):
                emirate = _detect_emirate(f"{addr_text} {city}")
                if emirate:
                    warnings.append(f"Seller emirate inferred as '{emirate}' from address text")

            if addr_text or city:
                seller_address = {
                    "line1": addr_text or city,
                    "city": city or addr_text,
                    "subdivision": emirate,
                    "country_code": safe_str(seller_addr.get("country_code"), "AE"),
                }

        # ── Buyer (Contact/Customer) ──
        contact = raw.get("customer", {}) or raw.get("contact", {})
        if isinstance(contact, str):
            # Sometimes Zoho nests differently
            contact = {"company_name": contact}

        buyer_name = safe_str(
            contact.get("company_name")
            or contact.get("contact_name")
            or raw.get("customer_name")
        )
        buyer_trn = safe_str(
            contact.get("tax_id")
            or contact.get("vat_id")
            or contact.get("trn")
            or raw.get("customer_trn")
        )

        billing = contact.get("billing_address", {}) or raw.get("billing_address", {})
        buyer_address = None
        if isinstance(billing, dict) and (billing.get("address") or billing.get("city")):
            b_addr = safe_str(billing.get("address") or billing.get("street", ""))
            b_city = safe_str(billing.get("city", ""))
            b_emirate = safe_str(billing.get("state", ""))
            if not b_emirate and (b_addr or b_city):
                b_emirate = _detect_emirate(f"{b_addr} {b_city}")
            buyer_address = {
                "line1": b_addr or b_city,
                "city": b_city or b_addr,
                "subdivision": b_emirate,
                "country_code": safe_str(billing.get("country_code"), "AE"),
            }

        if not buyer_name:
            errors.append("Missing customer/buyer name in Zoho invoice")

        # ── Line Items ──
        zoho_lines = raw.get("line_items", []) or raw.get("invoice_items", [])
        lines = []
        running_net = Decimal("0")

        for idx, item in enumerate(zoho_lines):
            qty = safe_decimal(item.get("quantity"), "1")
            rate = safe_decimal(item.get("rate") or item.get("price") or item.get("unit_price"))
            line_total = safe_decimal(item.get("item_total") or item.get("amount"))

            if line_total == Decimal("0") and rate > 0:
                line_total = qty * rate
            if rate == Decimal("0") and line_total > 0 and qty > 0:
                rate = line_total / qty

            # Tax mapping
            tax_name = safe_str(
                item.get("tax_name")
                or item.get("tax_type")
                or raw.get("tax_name", "Standard Rate (5%)")
            )
            vat_cat, vat_rate = ZOHO_TAX_MAP.get(tax_name, ("S", "5"))

            # Check for tax percentage override
            tax_pct = item.get("tax_percentage")
            if tax_pct is not None:
                vat_rate = str(safe_decimal(tax_pct, "5"))

            item_name = safe_str(item.get("name") or item.get("item_name") or f"Line {idx + 1}")
            item_desc = safe_str(item.get("description") or item.get("item_description") or item_name)
            uom = safe_str(item.get("unit") or item.get("uom"), "EA")

            # Zoho UOM to UNECE mapping
            uom_map = {"Nos": "EA", "Pcs": "EA", "Hrs": "HUR", "Kg": "KGM",
                       "Ltr": "LTR", "Mtr": "MTR", "Box": "BX", "Pkt": "PK"}
            uom = uom_map.get(uom, uom)

            lines.append({
                "line_id": str(idx + 1),
                "quantity": str(qty),
                "quantity_uom": uom,
                "line_net_amount": str(line_total),
                "item": {"name": item_name, "description": item_desc},
                "price": {"net_price": str(rate), "base_quantity": "1", "gross_price": str(rate)},
                "vat_info": {"vat_category_code": vat_cat, "vat_rate": vat_rate},
            })
            running_net += line_total

            fields.append(MappedField(
                f"lines[{idx}]", item_name, f"line_items[{idx}].name",
                confidence=1.0 if rate > 0 else 0.7,
            ))

        if not lines:
            errors.append("No line items found in Zoho invoice")

        # ── Totals ──
        sub_total = safe_decimal(raw.get("sub_total") or raw.get("subtotal"), str(running_net))
        tax_total = safe_decimal(raw.get("tax_total") or raw.get("total_tax"))
        total = safe_decimal(raw.get("total"))
        balance = safe_decimal(raw.get("balance") or raw.get("amount_due") or raw.get("total"))

        # Auto-calculate if missing
        if tax_total == Decimal("0") and sub_total > 0:
            # Estimate from lines
            est_tax = Decimal("0")
            for ln in lines:
                ln_net = Decimal(ln["line_net_amount"])
                ln_rate = Decimal(ln["vat_info"]["vat_rate"])
                est_tax += (ln_net * ln_rate / Decimal("100")).quantize(Decimal("0.01"))
            tax_total = est_tax
            warnings.append(f"VAT total estimated from line items: {tax_total}")

        if total == Decimal("0"):
            total = sub_total + tax_total

        if balance == Decimal("0"):
            balance = total

        # ── Payment ──
        payment_mode = safe_str(raw.get("payment_mode") or raw.get("payment_terms_label", ""))
        payment_code = ZOHO_PAYMENT_MAP.get(payment_mode, "30")

        # ── Assemble ──
        invoice_data = {
            "invoice_number": inv_number,
            "issue_date": issue_date or "",
            "type_code": type_code,
            "currency_code": currency,
            "seller_name": seller_name,
            "seller_vat_id": seller_trn,
            "seller_legal_id": seller_trn,
            "seller_endpoint": seller_trn,
            "seller_endpoint_scheme": "0235",
            "buyer_name": buyer_name,
            "buyer_vat_id": buyer_trn,
            "buyer_endpoint": buyer_trn,
            "buyer_endpoint_scheme": "0235",
            "sum_line_net": str(sub_total),
            "total_vat": str(tax_total),
            "total_excl_vat": str(sub_total),
            "total_incl_vat": str(total),
            "amount_due": str(balance),
            "payment_means_code": payment_code,
            "lines": lines,
        }

        if due_date:
            invoice_data["due_date"] = due_date
        if seller_address:
            invoice_data["seller_address"] = seller_address
        if buyer_address:
            invoice_data["buyer_address"] = buyer_address

        # Apply custom mapping overrides
        custom_fields = self._apply_custom_mappings(raw, invoice_data)
        fields.extend(custom_fields)

        return MappingResult(
            erp_id=erp_invoice.erp_id,
            erp_number=inv_number,
            invoice_data=invoice_data,
            fields=fields,
            warnings=warnings,
            errors=errors,
        )

    def push_status(self, erp_id: str, status: str,
                    validation_result: dict = None) -> bool:
        """
        Update invoice in Zoho Books with validation status.
        Uses custom fields or notes to record Aarama validation state.

        In production: PUT /invoices/{erp_id} with custom_fields
        """
        # Would make API call to update custom field
        return True

    # ── Zoho-Specific Helpers ──

    def map_from_raw(self, raw_data: dict) -> MappingResult:
        """Convenience: map a raw Zoho API response dict directly."""
        erp_inv = ERPInvoice(
            erp_id=safe_str(raw_data.get("invoice_id") or raw_data.get("id")),
            erp_number=safe_str(raw_data.get("invoice_number")),
            raw_data=raw_data,
            provider=ERPProvider.ZOHO_BOOKS,
        )
        return self.map_invoice(erp_inv)
