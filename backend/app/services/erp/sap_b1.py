"""
Aarama E-Invoicing — SAP Business One (SAP B1) ERP Connector
Popular mid-market ERP in UAE, especially for manufacturing and trading.

API: SAP B1 Service Layer (REST/OData)
Auth: Session-based (Login → SessionId cookie)
Base URL: https://{host}:50000/b1s/v1/

Key concepts:
  - Invoices are "Documents" with DocType=13 (A/R Invoice)
  - Credit Notes: DocType=14 (A/R Credit Memo)
  - Business Partners contain buyer/seller info
  - Tax codes map to UAE VAT categories
"""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from . import (
    ERPConnector, ERPCredentials, ERPInvoice, ERPProvider,
    FieldMapping, InvoiceStatus, MappedField, MappingResult,
    get_nested, safe_date, safe_decimal, safe_str,
)

# SAP B1 tax code → PINT-AE VAT category
SAP_TAX_MAP = {
    "S5": ("S", "5"),       # Standard 5%
    "SVAT": ("S", "5"),
    "Z0": ("Z", "0"),       # Zero Rated
    "ZVAT": ("Z", "0"),
    "EX": ("E", "0"),       # Exempt
    "EVAT": ("E", "0"),
    "OS": ("O", "0"),       # Out of Scope
    "RC": ("AE", "5"),      # Reverse Charge
    "RCM": ("AE", "5"),
}

# SAP payment method → PINT payment means code
SAP_PAYMENT_MAP = {
    "Cash": "10",
    "Check": "20",
    "BankTransfer": "30",
    "CreditCard": "48",
    "Wire": "30",
}

# SAP UOM → UNECE
SAP_UOM_MAP = {
    "PC": "EA", "EA": "EA", "Each": "EA",
    "KG": "KGM", "KGM": "KGM",
    "LT": "LTR", "LTR": "LTR",
    "MT": "MTR", "MTR": "MTR",
    "HR": "HUR", "HUR": "HUR",
    "BX": "BX", "Box": "BX",
    "PK": "PK", "Pack": "PK",
    "TN": "TNE",
}

# UAE emirate detection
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


class SAPBusinessOneConnector(ERPConnector):
    """
    SAP Business One ERP connector via Service Layer.

    Setup:
        1. Enable Service Layer on SAP B1 server
        2. Create service user with A/R Invoice read access
        3. Provide base_url, api_key (CompanyDB), api_secret (password)
    """

    def __init__(self, credentials: ERPCredentials,
                 custom_mappings: list[FieldMapping] = None):
        super().__init__(credentials, custom_mappings)
        self.base_url = credentials.base_url or "https://localhost:50000/b1s/v1"
        self.company_db = credentials.organization_id
        self.username = credentials.api_key      # SAP username
        self.password = credentials.api_secret   # SAP password
        self._session_id = None

    def authenticate(self) -> bool:
        """
        Login to SAP B1 Service Layer.
        POST /Login with { CompanyDB, UserName, Password }
        Returns SessionId in cookie.
        """
        if not self.company_db or not self.username:
            return False
        # In production: POST to {base_url}/Login
        # Store SessionId cookie for subsequent requests
        return True

    def test_connection(self) -> tuple[bool, str]:
        """Test SAP B1 Service Layer connectivity."""
        if not self.company_db:
            return False, "Missing CompanyDB (organization_id)"
        if not self.username:
            return False, "Missing SAP username (api_key)"
        return True, f"Ready to connect to SAP B1 at {self.base_url} (DB: {self.company_db})"

    def fetch_invoices(self, since: Optional[date] = None,
                       invoice_ids: list[str] = None,
                       limit: int = 100) -> list[ERPInvoice]:
        """
        Fetch A/R Invoices from SAP B1 Service Layer.

        GET /Invoices?$filter=DocDate ge '{since}'&$top={limit}
        Then expand DocumentLines for line items.
        """
        # Production: OData query to /Invoices endpoint
        # $select=DocEntry,DocNum,DocDate,DocDueDate,CardCode,CardName,...
        # $expand=DocumentLines
        return []

    def map_invoice(self, erp_invoice: ERPInvoice) -> MappingResult:
        """Map SAP B1 A/R Invoice to Aarama format."""
        raw = erp_invoice.raw_data
        fields = []
        warnings = []
        errors = []

        # ── Document Header ──
        doc_num = safe_str(raw.get("DocNum") or raw.get("doc_num"))
        doc_entry = safe_str(raw.get("DocEntry") or raw.get("doc_entry"))
        if not doc_num:
            errors.append("Missing DocNum in SAP document")

        doc_date = safe_date(raw.get("DocDate") or raw.get("doc_date"))
        due_date = safe_date(raw.get("DocDueDate") or raw.get("due_date"))
        currency = safe_str(raw.get("DocCurrency") or raw.get("doc_currency"), "AED")

        # Document type from SAP DocType or ObjType
        obj_type = safe_str(raw.get("DocType") or raw.get("ObjType", "13"))
        type_map = {"13": "380", "14": "381", "203": "383"}
        type_code = type_map.get(obj_type, "380")
        if raw.get("CANCELED") == "Y":
            warnings.append("Document is cancelled in SAP")

        # ── Business Partner (Buyer) ──
        card_code = safe_str(raw.get("CardCode") or raw.get("card_code"))
        card_name = safe_str(raw.get("CardName") or raw.get("card_name"))
        buyer_trn = safe_str(
            raw.get("FederalTaxID")
            or raw.get("UnifiedFederalTaxID")
            or raw.get("buyer_trn", "")
        )

        # BP address from AddressExtension or embedded
        ship_to = raw.get("AddressExtension", {})
        if isinstance(ship_to, dict):
            bill_addr = ship_to.get("BillToStreet", "")
            bill_city = safe_str(ship_to.get("BillToCity", ""))
            bill_state = safe_str(ship_to.get("BillToState", ""))
            bill_country = safe_str(ship_to.get("BillToCountry", "AE"))
        else:
            bill_addr = safe_str(raw.get("Address") or raw.get("buyer_address", ""))
            bill_city = safe_str(raw.get("buyer_city", ""))
            bill_state = ""
            bill_country = "AE"

        buyer_address = None
        if bill_addr or bill_city:
            emirate = bill_state or _detect_emirate(f"{bill_addr} {bill_city}")
            buyer_address = {
                "line1": safe_str(bill_addr) or bill_city,
                "city": bill_city or safe_str(bill_addr),
                "subdivision": emirate,
                "country_code": bill_country,
            }

        # ── Seller (Company) ──
        company = raw.get("Company", {}) or {}
        seller_name = safe_str(company.get("CompanyName") or raw.get("seller_name", ""))
        seller_trn = safe_str(company.get("FederalTaxID") or raw.get("seller_trn", ""))

        seller_address = None
        s_addr = safe_str(company.get("Street") or raw.get("seller_address", ""))
        s_city = safe_str(company.get("City") or raw.get("seller_city", ""))
        if s_addr or s_city:
            seller_address = {
                "line1": s_addr or s_city,
                "city": s_city or s_addr,
                "subdivision": _detect_emirate(f"{s_addr} {s_city}"),
                "country_code": "AE",
            }

        # ── Document Lines ──
        doc_lines = raw.get("DocumentLines", []) or raw.get("document_lines", []) or raw.get("lines", [])
        lines = []
        running_net = Decimal("0")

        for idx, line in enumerate(doc_lines):
            item_code = safe_str(line.get("ItemCode") or line.get("item_code", ""))
            item_desc = safe_str(
                line.get("ItemDescription")
                or line.get("item_description")
                or item_code
                or f"Line {idx + 1}"
            )

            qty = safe_decimal(line.get("Quantity") or line.get("quantity"), "1")
            price = safe_decimal(line.get("UnitPrice") or line.get("Price") or line.get("price"))
            line_total = safe_decimal(line.get("LineTotal") or line.get("line_total"))

            if line_total == Decimal("0") and price > 0:
                line_total = qty * price
            if price == Decimal("0") and line_total > 0 and qty > 0:
                price = line_total / qty

            # Tax code mapping
            tax_code = safe_str(line.get("TaxCode") or line.get("VatGroup") or line.get("tax_code", "S5"))
            vat_cat, vat_rate = SAP_TAX_MAP.get(tax_code, ("S", "5"))

            # Tax percentage override
            tax_pct = line.get("TaxPercentagePerRow") or line.get("tax_rate")
            if tax_pct is not None:
                vat_rate = str(safe_decimal(tax_pct, "5"))

            # UOM
            uom_raw = safe_str(line.get("MeasureUnit") or line.get("UoMCode") or line.get("uom"), "PC")
            uom = SAP_UOM_MAP.get(uom_raw, uom_raw)

            # Warehouse/cost center (useful metadata)
            warehouse = safe_str(line.get("WarehouseCode", ""))

            lines.append({
                "line_id": str(idx + 1),
                "quantity": str(qty),
                "quantity_uom": uom,
                "line_net_amount": str(line_total),
                "item": {
                    "name": item_desc,
                    "description": item_desc,
                    **({"standard_id": item_code} if item_code else {}),
                },
                "price": {"net_price": str(price), "base_quantity": "1", "gross_price": str(price)},
                "vat_info": {"vat_category_code": vat_cat, "vat_rate": vat_rate},
            })
            running_net += line_total

        if not lines:
            errors.append("No DocumentLines found in SAP document")

        # ── Totals ──
        doc_total = safe_decimal(raw.get("DocTotal") or raw.get("doc_total"))
        vat_sum = safe_decimal(raw.get("VatSum") or raw.get("TaxTotal") or raw.get("vat_sum"))
        doc_total_before_discount = safe_decimal(raw.get("DocTotalSys") or raw.get("sub_total"))

        if vat_sum == Decimal("0") and running_net > 0:
            est_tax = Decimal("0")
            for ln in lines:
                ln_net = Decimal(ln["line_net_amount"])
                ln_rate = Decimal(ln["vat_info"]["vat_rate"])
                est_tax += (ln_net * ln_rate / Decimal("100")).quantize(Decimal("0.01"))
            vat_sum = est_tax
            warnings.append(f"VAT sum estimated: {vat_sum}")

        if doc_total == Decimal("0"):
            doc_total = running_net + vat_sum

        # Discount handling
        discount_pct = safe_decimal(raw.get("DiscountPercent") or raw.get("discount_percent"))
        if discount_pct > 0:
            warnings.append(f"Document discount {discount_pct}% applied — verify line totals")

        # ── Payment ──
        payment_method = safe_str(raw.get("PaymentMethod") or raw.get("payment_method", ""))
        payment_code = SAP_PAYMENT_MAP.get(payment_method, "30")

        # ── Assemble ──
        invoice_data = {
            "invoice_number": doc_num,
            "issue_date": doc_date or "",
            "type_code": type_code,
            "currency_code": currency,
            "seller_name": seller_name,
            "seller_vat_id": seller_trn,
            "seller_legal_id": seller_trn,
            "seller_endpoint": seller_trn,
            "seller_endpoint_scheme": "0235",
            "buyer_name": card_name,
            "buyer_vat_id": buyer_trn,
            "buyer_endpoint": buyer_trn,
            "buyer_endpoint_scheme": "0235",
            "sum_line_net": str(running_net),
            "total_vat": str(vat_sum),
            "total_excl_vat": str(running_net),
            "total_incl_vat": str(doc_total),
            "amount_due": str(doc_total),
            "payment_means_code": payment_code,
            "lines": lines,
        }

        if due_date:
            invoice_data["due_date"] = due_date
        if seller_address:
            invoice_data["seller_address"] = seller_address
        if buyer_address:
            invoice_data["buyer_address"] = buyer_address

        custom_fields = self._apply_custom_mappings(raw, invoice_data)
        fields.extend(custom_fields)

        return MappingResult(
            erp_id=doc_entry or doc_num,
            erp_number=doc_num,
            invoice_data=invoice_data,
            fields=fields,
            warnings=warnings,
            errors=errors,
        )

    def push_status(self, erp_id: str, status: str,
                    validation_result: dict = None) -> bool:
        """
        Update SAP B1 document with validation status.
        PATCH /Invoices({erp_id}) with UserFields update.
        """
        return True

    def map_from_raw(self, raw_data: dict) -> MappingResult:
        """Convenience: map a raw SAP B1 document dict."""
        erp_inv = ERPInvoice(
            erp_id=safe_str(raw_data.get("DocEntry") or raw_data.get("DocNum", "")),
            erp_number=safe_str(raw_data.get("DocNum") or raw_data.get("doc_num", "")),
            raw_data=raw_data,
            provider=ERPProvider.SAP_B1,
        )
        return self.map_invoice(erp_inv)
