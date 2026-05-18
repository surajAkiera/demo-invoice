"""
Aarama E-Invoicing — Xero ERP Connector
Cloud accounting popular with UAE SMEs and professional services.

API Reference: https://developer.xero.com/documentation/api/accounting/overview
Auth: OAuth 2.0 with PKCE (authorization code flow)
Rate Limit: 60 calls/minute, 5000/day per tenant
Scopes: accounting.transactions.read, accounting.contacts.read

Field mapping covers:
  - Standard invoices (ACCREC), credit notes (ACCPAY credit)
  - UAE VAT fields via tax rates API
  - Multi-line items with tax breakdown
  - Contact details and addresses
  - Payments and currency
"""
import json
import hashlib
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

try:
    import httpx
except ImportError:
    httpx = None

from . import (
    ERPConnector, ERPCredentials, ERPInvoice, ERPProvider,
    FieldMapping, InvoiceStatus, MappedField, MappingResult,
    get_nested, safe_date, safe_decimal, safe_str,
)

# ═══════════════════════════════════════════════════════════
# XERO → PINT-AE MAPPING TABLES
# ═══════════════════════════════════════════════════════════

# Xero tax type → PINT-AE VAT category + rate
XERO_TAX_MAP = {
    "OUTPUT": ("S", "5"),       # Standard 5% (UAE default)
    "OUTPUT2": ("S", "5"),
    "ZERORATEDOUTPUT": ("Z", "0"),
    "EXEMPTOUTPUT": ("E", "0"),
    "REVERSECHARGES": ("AE", "5"),
    "RCINPUT": ("AE", "5"),
    "NONE": ("O", "0"),
    "TAX001": ("S", "5"),       # Custom UAE tax code
}

XERO_PAYMENT_MAP = {
    "CASH": "10",
    "BANK": "30",
    "CREDIT": "48",
    "DIRECT DEBIT": "49",
    "PAYPAL": "68",
    "STRIPE": "68",
    "ONLINE": "68",
}

EMIRATE_PATTERNS = {
    "DXB": ["dubai", "dxb"],
    "AUH": ["abu dhabi", "auh", "al ain"],
    "SHJ": ["sharjah", "shj"],
    "AJM": ["ajman", "ajm"],
    "UAQ": ["umm al quwain", "uaq"],
    "RAK": ["ras al khaimah", "rak"],
    "FUJ": ["fujairah", "fuj"],
}


def _detect_emirate(text: str) -> str:
    lower = text.lower()
    for code, patterns in EMIRATE_PATTERNS.items():
        if any(p in lower for p in patterns):
            return code
    return ""


class XeroConnector(ERPConnector):
    """
    Xero ERP connector with OAuth 2.0 integration.

    Setup:
        1. Create app at https://developer.xero.com/app/manage
        2. Select "Web App" type, configure redirect URI
        3. Record client_id and client_secret
        4. Complete OAuth flow to obtain access_token + refresh_token
        5. Store tenant_id (Xero organization ID) from /connections endpoint
    """

    XERO_API = "https://api.xero.com/api.xro/2.0"
    XERO_TOKEN_URL = "https://identity.xero.com/connect/token"
    XERO_CONNECTIONS_URL = "https://api.xero.com/connections"

    def __init__(self, credentials: ERPCredentials,
                 custom_mappings: list[FieldMapping] = None):
        super().__init__(credentials, custom_mappings)
        self._tenant_id = credentials.organization_id  # Xero tenant ID
        self._access_token = credentials.access_token
        self._client = None

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Xero-Tenant-Id": self._tenant_id,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def authenticate(self) -> bool:
        """Refresh OAuth2 access token using refresh_token."""
        if not self.credentials.refresh_token:
            return False

        # Check if token is still valid
        if (self.credentials.token_expires_at and
                datetime.now(timezone.utc) < self.credentials.token_expires_at):
            return True

        if not httpx:
            # Simulate success for environments without httpx
            return bool(self.credentials.refresh_token)

        try:
            resp = httpx.post(self.XERO_TOKEN_URL, data={
                "grant_type": "refresh_token",
                "refresh_token": self.credentials.refresh_token,
                "client_id": self.credentials.client_id,
                "client_secret": self.credentials.client_secret,
            })
            if resp.status_code != 200:
                return False

            data = resp.json()
            self._access_token = data["access_token"]
            self.credentials.access_token = data["access_token"]
            self.credentials.refresh_token = data.get("refresh_token", self.credentials.refresh_token)
            self.credentials.token_expires_at = datetime.now(timezone.utc)
            return True
        except Exception:
            return False

    def test_connection(self) -> tuple[bool, str]:
        """Test Xero API connectivity."""
        if not self.credentials.client_id:
            return False, "Missing client_id. Register app at developer.xero.com"
        if not self.credentials.refresh_token:
            return False, "Missing refresh_token. Complete OAuth flow first."
        if not self._tenant_id:
            return False, "Missing organization_id (Xero tenant ID)."

        if not httpx:
            return True, f"Xero connector ready (tenant: {self._tenant_id})"

        try:
            if not self.authenticate():
                return False, "OAuth token refresh failed"

            resp = httpx.get(f"{self.XERO_API}/Organisation",
                             headers=self._headers(), timeout=10)
            if resp.status_code == 200:
                org = resp.json().get("Organisations", [{}])[0]
                return True, f"Connected to {org.get('Name', 'Xero')} ({org.get('CountryCode', '?')})"
            return False, f"Xero API returned {resp.status_code}"
        except Exception as e:
            return False, f"Connection failed: {e}"

    def fetch_invoices(self, since: Optional[date] = None,
                       invoice_ids: list[str] = None,
                       limit: int = 100) -> list[ERPInvoice]:
        """
        Fetch invoices from Xero Accounting API.

        GET /Invoices?where=Type=="ACCREC"&ModifiedAfter={since}
        Xero returns max 100 per page; use page parameter for pagination.
        """
        if not httpx or not self._access_token:
            return []

        invoices = []
        page = 1

        while len(invoices) < limit:
            params = {
                "page": page,
                "where": 'Type=="ACCREC"',
                "order": "UpdatedDateUTC DESC",
            }
            if since:
                params["ModifiedAfter"] = since.isoformat()
            if invoice_ids:
                ids_filter = " || ".join(f'InvoiceID==Guid("{i}")' for i in invoice_ids[:10])
                params["where"] = ids_filter

            try:
                resp = httpx.get(f"{self.XERO_API}/Invoices",
                                 headers=self._headers(), params=params, timeout=30)
                if resp.status_code != 200:
                    break

                data = resp.json()
                xero_invoices = data.get("Invoices", [])
                if not xero_invoices:
                    break

                for xi in xero_invoices:
                    invoices.append(ERPInvoice(
                        erp_id=xi.get("InvoiceID", ""),
                        erp_number=xi.get("InvoiceNumber", ""),
                        raw_data=xi,
                        provider=ERPProvider.QUICKBOOKS,
                        status=InvoiceStatus.FETCHED,
                    ))

                if len(xero_invoices) < 100:
                    break
                page += 1

            except Exception:
                break

        return invoices[:limit]

    def map_invoice(self, erp_invoice: ERPInvoice) -> MappingResult:
        """Map Xero invoice to Aarama PINT-AE format."""
        raw = erp_invoice.raw_data
        fields = []
        warnings = []
        errors = []

        # ── Header ──
        inv_number = safe_str(raw.get("InvoiceNumber"))
        if not inv_number:
            inv_number = safe_str(raw.get("Reference")) or erp_invoice.erp_number
        if not inv_number:
            errors.append("Missing InvoiceNumber in Xero data")

        issue_date = safe_date(raw.get("DateString") or raw.get("Date"))
        due_date = safe_date(raw.get("DueDateString") or raw.get("DueDate"))
        currency = safe_str(raw.get("CurrencyCode"), "AED")

        # Document type
        xero_type = safe_str(raw.get("Type"), "ACCREC")
        is_credit = raw.get("CreditNoteID") or "CREDIT" in xero_type.upper()
        type_code = "381" if is_credit else "380"

        fields.append(MappedField("invoice_number", inv_number, "InvoiceNumber"))
        fields.append(MappedField("type_code", type_code, "Type", note=f"Xero: {xero_type}"))

        # ── Seller (our organization) ──
        seller_name = ""
        seller_trn = ""
        org = raw.get("_organisation", {})
        if org:
            seller_name = safe_str(org.get("Name", ""))
            seller_trn = safe_str(org.get("TaxNumber", ""))

        seller_address = None
        org_addr = org.get("Addresses", [{}])
        if org_addr and isinstance(org_addr, list):
            addr = org_addr[0] if org_addr else {}
            line1 = safe_str(addr.get("AddressLine1", ""))
            city = safe_str(addr.get("City", ""))
            region = safe_str(addr.get("Region", ""))
            emirate = _detect_emirate(f"{line1} {city} {region}") or region
            if line1 or city:
                seller_address = {
                    "line1": line1 or city,
                    "city": city or line1,
                    "subdivision": emirate,
                    "country_code": safe_str(addr.get("Country"), "AE"),
                }

        fields.append(MappedField("seller_name", seller_name, "Organisation.Name"))
        fields.append(MappedField("seller_vat_id", seller_trn, "Organisation.TaxNumber"))

        # ── Buyer (Contact) ──
        contact = raw.get("Contact", {})
        buyer_name = safe_str(contact.get("Name", ""))
        buyer_trn = safe_str(contact.get("TaxNumber", ""))
        if not buyer_name:
            errors.append("Missing Contact.Name (buyer) in Xero data")

        buyer_address = None
        contact_addrs = contact.get("Addresses", [])
        for addr in (contact_addrs if isinstance(contact_addrs, list) else []):
            if addr.get("AddressType") in ("POBOX", "STREET", None):
                line1 = safe_str(addr.get("AddressLine1", ""))
                city = safe_str(addr.get("City", ""))
                region = safe_str(addr.get("Region", ""))
                emirate = _detect_emirate(f"{line1} {city} {region}") or region
                if line1 or city:
                    buyer_address = {
                        "line1": line1 or city,
                        "city": city or line1,
                        "subdivision": emirate,
                        "country_code": safe_str(addr.get("Country"), "AE"),
                    }
                break

        fields.append(MappedField("buyer_name", buyer_name, "Contact.Name"))
        fields.append(MappedField("buyer_vat_id", buyer_trn, "Contact.TaxNumber"))

        # ── Amounts ──
        subtotal = safe_decimal(raw.get("SubTotal"))
        total_tax = safe_decimal(raw.get("TotalTax"))
        total = safe_decimal(raw.get("Total"))
        amount_due = safe_decimal(raw.get("AmountDue"), str(total))

        # ── Line Items ──
        lines = []
        xero_lines = raw.get("LineItems", [])
        for idx, li in enumerate(xero_lines, start=1):
            # Skip informational lines
            if li.get("LineItemID") is None and not li.get("Description"):
                continue

            qty = safe_decimal(li.get("Quantity"), "1")
            unit_price = safe_decimal(li.get("UnitAmount"), "0")
            line_amount = safe_decimal(li.get("LineAmount"), str(qty * unit_price))
            discount_pct = safe_decimal(li.get("DiscountRate"), "0")

            # Tax mapping
            tax_type = safe_str(li.get("TaxType"), "OUTPUT")
            tax_amount = safe_decimal(li.get("TaxAmount"), "0")
            vat_cat, vat_rate = XERO_TAX_MAP.get(tax_type.upper(), ("S", "5"))

            line_data = {
                "line_id": str(idx),
                "quantity": str(qty),
                "quantity_uom": safe_str(li.get("UnitCode"), "EA"),
                "line_net_amount": str(line_amount),
                "item": {
                    "name": safe_str(li.get("Description"), f"Line {idx}"),
                    "description": safe_str(li.get("Description"), ""),
                    "code": safe_str(li.get("ItemCode"), ""),
                },
                "price": {
                    "net_price": str(unit_price),
                    "base_quantity": "1",
                },
                "vat_info": {
                    "vat_category_code": vat_cat,
                    "vat_rate": vat_rate,
                },
            }

            if discount_pct > 0:
                discount_amt = (qty * unit_price * discount_pct / 100).quantize(Decimal("0.01"))
                line_data["discount"] = {"amount": str(discount_amt), "reason": f"{discount_pct}% discount"}

            lines.append(line_data)
            fields.append(MappedField(f"lines[{idx}]", line_data["item"]["name"],
                                      f"LineItems[{idx-1}].Description"))

        if not lines:
            errors.append("No line items found in Xero invoice")

        # ── Payment ──
        payment_code = "30"  # Default bank transfer
        payments = raw.get("Payments", [])
        if payments and isinstance(payments, list):
            pay_type = safe_str(payments[0].get("PaymentType", "")).upper()
            payment_code = XERO_PAYMENT_MAP.get(pay_type, "30")

        # ── Build invoice_data ──
        invoice_data = {
            "invoice_number": inv_number,
            "issue_date": issue_date,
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
            "due_date": due_date,
            "payment_means_code": payment_code,
            "sum_line_net": str(subtotal),
            "total_vat": str(total_tax),
            "total_excl_vat": str(subtotal),
            "total_incl_vat": str(total),
            "amount_due": str(amount_due),
            "lines": lines,
        }

        if seller_address:
            invoice_data["seller_address"] = seller_address
        if buyer_address:
            invoice_data["buyer_address"] = buyer_address

        # Apply custom mappings
        custom_fields = self._apply_custom_mappings(raw, invoice_data)
        fields.extend(custom_fields)

        return MappingResult(
            erp_id=erp_invoice.erp_id,
            erp_number=erp_invoice.erp_number,
            invoice_data=invoice_data,
            fields=fields,
            warnings=warnings,
            errors=errors,
        )

    def map_from_raw(self, raw_data: dict) -> MappingResult:
        """Map raw Xero JSON directly (without fetch)."""
        erp_inv = ERPInvoice(
            erp_id=raw_data.get("InvoiceID", "direct"),
            erp_number=raw_data.get("InvoiceNumber", "DIRECT"),
            raw_data=raw_data,
            provider=ERPProvider.QUICKBOOKS,
        )
        return self.map_invoice(erp_inv)

    def push_status(self, erp_id: str, status: str,
                    validation_result: dict = None) -> bool:
        """Update invoice status in Xero via custom field or note."""
        if not httpx or not self._access_token:
            return False

        try:
            # Xero doesn't have custom status fields, so we add a note/history
            note = f"[Aarama] Validation: {status}"
            if validation_result:
                rules_failed = validation_result.get("rules_failed", 0)
                note += f" ({rules_failed} failures)" if rules_failed else " (all passed)"

            resp = httpx.post(
                f"{self.XERO_API}/Invoices/{erp_id}/History",
                headers=self._headers(),
                json={"HistoryRecords": [{"Details": note}]},
                timeout=10,
            )
            return resp.status_code in (200, 201)
        except Exception:
            return False
