"""
Aarama E-Invoicing — QuickBooks Online ERP Connector
Popular cloud accounting for UAE SMEs, freelancers, and professional services.

API Reference: https://developer.intuit.com/app/developer/qbo/docs/api/accounting/all-entities/invoice
Auth: OAuth 2.0 (authorization code flow)
Rate Limit: 500 requests/minute per realm
Base URL: https://quickbooks.api.intuit.com/v3/company/{realmId}

Field mapping covers:
  - Standard invoices, credit memos (381)
  - UAE VAT via custom tax codes
  - Multi-line items with ItemBasedExpenseLineDetail or SalesItemLineDetail
  - Customer details, addresses
  - Multi-currency with exchange rates
"""
import json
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
# QBO → PINT-AE MAPPING TABLES
# ═══════════════════════════════════════════════════════════

# QBO tax rate name patterns → PINT-AE
QBO_TAX_MAP = {
    "standard": ("S", "5"),
    "5%": ("S", "5"),
    "vat 5%": ("S", "5"),
    "uae vat": ("S", "5"),
    "zero": ("Z", "0"),
    "zero rated": ("Z", "0"),
    "0%": ("Z", "0"),
    "exempt": ("E", "0"),
    "tax exempt": ("E", "0"),
    "out of scope": ("O", "0"),
    "reverse charge": ("AE", "5"),
    "rcm": ("AE", "5"),
}

QBO_PAYMENT_MAP = {
    "Cash": "10",
    "Check": "20",
    "CreditCard": "48",
    "EFT": "30",
    "Other": "30",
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


def _resolve_tax(tax_code_ref: dict, tax_lines: list) -> tuple[str, str]:
    """Resolve QBO TaxCodeRef to PINT-AE category + rate."""
    # Try from TxnTaxDetail lines first
    for tl in tax_lines:
        detail = tl.get("TaxLineDetail", {})
        rate = detail.get("TaxPercent")
        if rate is not None:
            rate_val = Decimal(str(rate))
            if rate_val == 5:
                return "S", "5"
            elif rate_val == 0:
                return "Z", "0"
            return "S", str(rate_val)

    # Fallback: check tax code ref value
    ref_val = safe_str(tax_code_ref.get("value", "")) if tax_code_ref else ""
    if ref_val in ("NON", "0"):
        return "O", "0"
    if ref_val in ("TAX", "1"):
        return "S", "5"

    return "S", "5"  # UAE default


class QuickBooksConnector(ERPConnector):
    """
    QuickBooks Online ERP connector.

    Setup:
        1. Create app at https://developer.intuit.com/
        2. Select OAuth 2.0, configure redirect URI
        3. Record client_id (Consumer Key) and client_secret (Consumer Secret)
        4. Complete OAuth flow → access_token + refresh_token
        5. Store realmId as organization_id
    """

    QBO_BASE = "https://quickbooks.api.intuit.com/v3/company"
    QBO_TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"

    def __init__(self, credentials: ERPCredentials,
                 custom_mappings: list[FieldMapping] = None):
        super().__init__(credentials, custom_mappings)
        self._realm_id = credentials.organization_id
        self._access_token = credentials.access_token

    @property
    def _api_base(self) -> str:
        return f"{self.QBO_BASE}/{self._realm_id}"

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def authenticate(self) -> bool:
        """Refresh OAuth2 token via Intuit token endpoint."""
        if not self.credentials.refresh_token:
            return False

        if (self.credentials.token_expires_at and
                datetime.now(timezone.utc) < self.credentials.token_expires_at):
            return True

        if not httpx:
            return bool(self.credentials.refresh_token)

        try:
            import base64
            auth = base64.b64encode(
                f"{self.credentials.client_id}:{self.credentials.client_secret}".encode()
            ).decode()

            resp = httpx.post(self.QBO_TOKEN_URL,
                headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
                data={"grant_type": "refresh_token", "refresh_token": self.credentials.refresh_token},
            )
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
        """Test QBO API connectivity."""
        if not self.credentials.client_id:
            return False, "Missing client_id. Register app at developer.intuit.com"
        if not self.credentials.refresh_token:
            return False, "Missing refresh_token. Complete OAuth flow."
        if not self._realm_id:
            return False, "Missing organization_id (QBO realmId)."

        if not httpx:
            return True, f"QuickBooks connector ready (realm: {self._realm_id})"

        try:
            if not self.authenticate():
                return False, "OAuth token refresh failed"

            resp = httpx.get(
                f"{self._api_base}/companyinfo/{self._realm_id}",
                headers=self._headers(), timeout=10,
            )
            if resp.status_code == 200:
                info = resp.json().get("CompanyInfo", {})
                return True, f"Connected to {info.get('CompanyName', 'QBO')} (realm {self._realm_id})"
            return False, f"QBO API returned {resp.status_code}"
        except Exception as e:
            return False, f"Connection failed: {e}"

    def fetch_invoices(self, since: Optional[date] = None,
                       invoice_ids: list[str] = None,
                       limit: int = 100) -> list[ERPInvoice]:
        """
        Fetch invoices via QBO Query API.

        SELECT * FROM Invoice WHERE MetaData.LastUpdatedTime > '{since}'
        ORDERBY MetaData.LastUpdatedTime DESC MAXRESULTS {limit}
        """
        if not httpx or not self._access_token:
            return []

        invoices = []
        start_pos = 1

        while len(invoices) < limit:
            batch = min(limit - len(invoices), 100)  # QBO max 1000 per query

            if invoice_ids:
                ids_str = ", ".join(f"'{i}'" for i in invoice_ids[:100])
                query = f"SELECT * FROM Invoice WHERE Id IN ({ids_str})"
            else:
                query = "SELECT * FROM Invoice"
                if since:
                    query += f" WHERE MetaData.LastUpdatedTime > '{since.isoformat()}'"
                query += f" ORDERBY MetaData.LastUpdatedTime DESC STARTPOSITION {start_pos} MAXRESULTS {batch}"

            try:
                resp = httpx.get(
                    f"{self._api_base}/query",
                    headers=self._headers(),
                    params={"query": query, "minorversion": "65"},
                    timeout=30,
                )
                if resp.status_code != 200:
                    break

                data = resp.json().get("QueryResponse", {})
                qbo_invoices = data.get("Invoice", [])
                if not qbo_invoices:
                    break

                for qi in qbo_invoices:
                    invoices.append(ERPInvoice(
                        erp_id=safe_str(qi.get("Id")),
                        erp_number=safe_str(qi.get("DocNumber", "")),
                        raw_data=qi,
                        provider=ERPProvider.QUICKBOOKS,
                        status=InvoiceStatus.FETCHED,
                    ))

                if len(qbo_invoices) < batch:
                    break
                start_pos += batch

            except Exception:
                break

        return invoices[:limit]

    def map_invoice(self, erp_invoice: ERPInvoice) -> MappingResult:
        """Map QBO invoice to Aarama PINT-AE format."""
        raw = erp_invoice.raw_data
        fields = []
        warnings = []
        errors = []

        # ── Header ──
        inv_number = safe_str(raw.get("DocNumber"))
        if not inv_number:
            inv_number = safe_str(raw.get("Id", ""))
            warnings.append("Using QBO Id as invoice number (DocNumber missing)")
        if not inv_number:
            errors.append("Missing DocNumber in QBO data")

        issue_date = safe_date(raw.get("TxnDate"))
        due_date = safe_date(raw.get("DueDate"))
        currency = safe_str(raw.get("CurrencyRef", {}).get("value"), "AED")

        # Document type: check if credit memo
        is_credit = bool(raw.get("CreditMemoRef"))
        type_code = "381" if is_credit else "380"

        fields.append(MappedField("invoice_number", inv_number, "DocNumber"))
        fields.append(MappedField("type_code", type_code, "CreditMemoRef"))

        # ── Tax info ──
        tax_detail = raw.get("TxnTaxDetail", {})
        tax_lines = tax_detail.get("TaxLine", [])
        total_tax = safe_decimal(tax_detail.get("TotalTax"), "0")

        # ── Seller (Company) ──
        # QBO company info is typically fetched separately; may be embedded
        company = raw.get("_companyInfo", {})
        seller_name = safe_str(company.get("CompanyName", ""))
        seller_trn = safe_str(company.get("TaxNumber", "")
                              or get_nested(company, "CompanyAddr.TaxNumber", ""))

        seller_address = None
        company_addr = company.get("CompanyAddr", {})
        if company_addr:
            line1 = safe_str(company_addr.get("Line1", ""))
            city = safe_str(company_addr.get("City", ""))
            region = safe_str(company_addr.get("CountrySubDivisionCode", ""))
            emirate = _detect_emirate(f"{line1} {city} {region}") or region
            if line1 or city:
                seller_address = {
                    "line1": line1 or city,
                    "city": city or line1,
                    "subdivision": emirate,
                    "country_code": safe_str(company_addr.get("Country"), "AE"),
                }

        fields.append(MappedField("seller_name", seller_name, "CompanyInfo.CompanyName"))

        # ── Buyer (Customer) ──
        customer_ref = raw.get("CustomerRef", {})
        buyer_name = safe_str(customer_ref.get("name", ""))
        # QBO doesn't store TRN natively; check custom fields
        buyer_trn = ""
        custom_fields = raw.get("CustomField", [])
        for cf in (custom_fields if isinstance(custom_fields, list) else []):
            name_lower = safe_str(cf.get("Name", "")).lower()
            if any(x in name_lower for x in ["trn", "tax", "vat"]):
                buyer_trn = safe_str(cf.get("StringValue", ""))
                break

        if not buyer_name:
            errors.append("Missing CustomerRef.name (buyer) in QBO data")

        buyer_address = None
        bill_addr = raw.get("BillAddr", {}) or raw.get("ShipAddr", {})
        if bill_addr:
            line1 = safe_str(bill_addr.get("Line1", ""))
            city = safe_str(bill_addr.get("City", ""))
            region = safe_str(bill_addr.get("CountrySubDivisionCode", ""))
            emirate = _detect_emirate(f"{line1} {city} {region}") or region
            if line1 or city:
                buyer_address = {
                    "line1": line1 or city,
                    "city": city or line1,
                    "subdivision": emirate,
                    "country_code": safe_str(bill_addr.get("Country"), "AE"),
                }

        fields.append(MappedField("buyer_name", buyer_name, "CustomerRef.name"))
        fields.append(MappedField("buyer_vat_id", buyer_trn, "CustomField[TRN]"))

        # ── Amounts ──
        subtotal = safe_decimal(raw.get("TotalAmt"), "0") - total_tax  # QBO TotalAmt includes tax
        total = safe_decimal(raw.get("TotalAmt"), "0")
        balance = safe_decimal(raw.get("Balance"), str(total))

        # ── Line Items ──
        lines = []
        qbo_lines = raw.get("Line", [])
        line_idx = 0

        for li in qbo_lines:
            detail_type = li.get("DetailType", "")
            if detail_type not in ("SalesItemLineDetail", "ItemBasedExpenseLineDetail"):
                # Skip SubTotalLineDetail, DescriptionOnly, etc.
                continue

            line_idx += 1
            detail = li.get(detail_type, {})

            qty = safe_decimal(detail.get("Qty"), "1")
            unit_price = safe_decimal(detail.get("UnitPrice"), "0")
            line_amount = safe_decimal(li.get("Amount"), str(qty * unit_price))

            # Tax
            tax_code_ref = detail.get("TaxCodeRef", {})
            vat_cat, vat_rate = _resolve_tax(tax_code_ref, tax_lines)

            # Item reference
            item_ref = detail.get("ItemRef", {})
            description = safe_str(li.get("Description", ""))
            item_name = safe_str(item_ref.get("name", "")) or description or f"Line {line_idx}"

            line_data = {
                "line_id": str(line_idx),
                "quantity": str(qty),
                "quantity_uom": "EA",
                "line_net_amount": str(line_amount),
                "item": {
                    "name": item_name,
                    "description": description,
                    "code": safe_str(item_ref.get("value", "")),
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

            # Discount
            discount_pct = safe_decimal(detail.get("DiscountRate"), "0")
            discount_amt = safe_decimal(detail.get("DiscountAmt"), "0")
            if discount_pct > 0 or discount_amt > 0:
                if discount_amt == 0:
                    discount_amt = (qty * unit_price * discount_pct / 100).quantize(Decimal("0.01"))
                line_data["discount"] = {"amount": str(discount_amt)}

            lines.append(line_data)
            fields.append(MappedField(f"lines[{line_idx}]", item_name, f"Line[{line_idx}].Description"))

        if not lines:
            errors.append("No SalesItemLineDetail lines found in QBO invoice")

        # Recalculate subtotal from lines if needed
        if subtotal <= 0 and lines:
            subtotal = sum(safe_decimal(ln["line_net_amount"]) for ln in lines)

        # ── Payment ──
        payment_method = safe_str(get_nested(raw, "PaymentMethodRef.name", "")).strip()
        payment_code = QBO_PAYMENT_MAP.get(payment_method, "30")

        # ── Currency exchange ──
        exchange_rate = raw.get("ExchangeRate")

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
            "amount_due": str(balance),
            "lines": lines,
        }

        if seller_address:
            invoice_data["seller_address"] = seller_address
        if buyer_address:
            invoice_data["buyer_address"] = buyer_address
        if exchange_rate and currency != "AED":
            invoice_data["exchange_rate"] = str(exchange_rate)
            warnings.append(f"Exchange rate {exchange_rate} applied for {currency}→AED")

        # Apply custom mappings
        custom_fields_mapped = self._apply_custom_mappings(raw, invoice_data)
        fields.extend(custom_fields_mapped)

        return MappingResult(
            erp_id=erp_invoice.erp_id,
            erp_number=erp_invoice.erp_number,
            invoice_data=invoice_data,
            fields=fields,
            warnings=warnings,
            errors=errors,
        )

    def map_from_raw(self, raw_data: dict) -> MappingResult:
        """Map raw QBO JSON directly (without fetch)."""
        erp_inv = ERPInvoice(
            erp_id=safe_str(raw_data.get("Id", "direct")),
            erp_number=safe_str(raw_data.get("DocNumber", "DIRECT")),
            raw_data=raw_data,
            provider=ERPProvider.QUICKBOOKS,
        )
        return self.map_invoice(erp_inv)

    def push_status(self, erp_id: str, status: str,
                    validation_result: dict = None) -> bool:
        """
        Update invoice in QBO with validation status.
        QBO supports private notes and custom fields on invoices.
        """
        if not httpx or not self._access_token:
            return False

        try:
            # Read current invoice to get SyncToken
            resp = httpx.get(
                f"{self._api_base}/invoice/{erp_id}",
                headers=self._headers(),
                params={"minorversion": "65"},
                timeout=10,
            )
            if resp.status_code != 200:
                return False

            inv = resp.json().get("Invoice", {})
            sync_token = inv.get("SyncToken", "0")

            note = f"[Aarama] Validation: {status}"
            if validation_result:
                rules_failed = validation_result.get("rules_failed", 0)
                note += f" ({rules_failed} failures)" if rules_failed else " (all passed)"

            existing_note = safe_str(inv.get("PrivateNote", ""))
            new_note = f"{existing_note}\n{note}" if existing_note else note

            update_resp = httpx.post(
                f"{self._api_base}/invoice",
                headers=self._headers(),
                params={"minorversion": "65"},
                json={
                    "Id": erp_id,
                    "SyncToken": sync_token,
                    "sparse": True,
                    "PrivateNote": new_note[-4000:],  # QBO limit
                },
                timeout=10,
            )
            return update_resp.status_code == 200
        except Exception:
            return False
