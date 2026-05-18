"""
Aarama E-Invoicing — Tally Prime ERP Connector
Dominant accounting software for Indian-owned UAE businesses.

Protocol: XML over HTTP (Tally ODBC/HTTP server on port 9000)
Auth: No authentication (local network access)
Data: Vouchers (Sales/Credit Note/Debit Note) in TDL XML format

Key concepts:
  - Tally uses "Vouchers" not "Invoices"
  - Sales voucher = Invoice (380)
  - Credit Note voucher = Credit Note (381)
  - Debit Note voucher = Debit Note (383)
  - Ledgers contain party (buyer) and tax info
  - Stock items contain product/service details
"""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional
import re

from . import (
    ERPConnector, ERPCredentials, ERPInvoice, ERPProvider,
    FieldMapping, InvoiceStatus, MappedField, MappingResult,
    get_nested, safe_date, safe_decimal, safe_str,
)

# Tally voucher type → PINT-AE document type
TALLY_TYPE_MAP = {
    "Sales": "380",
    "Sales Invoice": "380",
    "Tax Invoice": "380",
    "Credit Note": "381",
    "Debit Note": "383",
    "Receipt Note": "380",
}

# Tally tax duty → VAT category
TALLY_TAX_MAP = {
    "Output VAT @ 5%": ("S", "5"),
    "Output VAT 5%": ("S", "5"),
    "VAT 5%": ("S", "5"),
    "VAT @ 5%": ("S", "5"),
    "Standard Rate": ("S", "5"),
    "Zero Rated": ("Z", "0"),
    "Zero Rate": ("Z", "0"),
    "Exempt": ("E", "0"),
    "VAT Exempt": ("E", "0"),
    "Out of Scope": ("O", "0"),
    "Reverse Charge Mechanism": ("AE", "5"),
    "RCM": ("AE", "5"),
}

# Tally UOM → UNECE
TALLY_UOM_MAP = {
    "Nos": "EA", "Nos.": "EA", "nos": "EA", "Numbers": "EA",
    "Pcs": "EA", "Pcs.": "EA",
    "Kgs": "KGM", "Kgs.": "KGM", "kg": "KGM",
    "Ltrs": "LTR", "Ltrs.": "LTR", "ltr": "LTR",
    "Mtrs": "MTR", "Mtrs.": "MTR", "mtr": "MTR",
    "Box": "BX", "Boxes": "BX",
    "Hrs": "HUR", "Hours": "HUR",
    "Sqm": "MTK", "Sqft": "FTK",
    "Tons": "TNE", "MT": "TNE",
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


def _extract_trn(text: str) -> str:
    """Extract 15-digit TRN from Tally ledger data."""
    if not text:
        return ""
    # Look for 15-digit number starting with 100
    match = re.search(r"100\d{12}", text.replace(" ", "").replace("-", ""))
    return match.group(0) if match else text.strip()


class TallyPrimeConnector(ERPConnector):
    """
    Tally Prime ERP connector.

    Setup:
        1. Enable Tally ODBC server (port 9000)
        2. Ensure Tally is running with target company open
        3. Provide host/port in credentials
    """

    # TDL XML request to export sales vouchers
    EXPORT_REQUEST = """
    <ENVELOPE>
        <HEADER>
            <VERSION>1</VERSION>
            <TALLYREQUEST>Export</TALLYREQUEST>
            <TYPE>Data</TYPE>
            <ID>Aarama E-Invoice Export</ID>
        </HEADER>
        <BODY>
            <DESC>
                <STATICVARIABLES>
                    <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
                    <SVCURRENTCOMPANY>{company}</SVCURRENTCOMPANY>
                </STATICVARIABLES>
                <TDL>
                    <TDLMESSAGE>
                        <REPORT NAME="Aarama E-Invoice Export">
                            <FORMS>Aarama Voucher Form</FORMS>
                            <USE>Aarama Voucher Collection</USE>
                        </REPORT>
                        <COLLECTION NAME="Aarama Voucher Collection">
                            <TYPE>Voucher</TYPE>
                            <FILTER>AaramaDateFilter</FILTER>
                            <FILTER>AaramaTypeFilter</FILTER>
                        </COLLECTION>
                        <SYSTEM TYPE="Formulae" NAME="AaramaDateFilter">
                            $Date >= {date_from} AND $Date <= {date_to}
                        </SYSTEM>
                        <SYSTEM TYPE="Formulae" NAME="AaramaTypeFilter">
                            $$IsSales:$VoucherTypeName OR
                            $$IsCreditNote:$VoucherTypeName OR
                            $$IsDebitNote:$VoucherTypeName
                        </SYSTEM>
                    </TDLMESSAGE>
                </TDL>
            </DESC>
        </BODY>
    </ENVELOPE>
    """

    def __init__(self, credentials: ERPCredentials,
                 custom_mappings: list[FieldMapping] = None):
        super().__init__(credentials, custom_mappings)
        self.host = credentials.tally_host or "localhost"
        self.port = credentials.tally_port or 9000
        self.company = credentials.company_name

    def authenticate(self) -> bool:
        """Tally has no auth — just verify connectivity."""
        ok, _ = self.test_connection()
        return ok

    def test_connection(self) -> tuple[bool, str]:
        """Test Tally HTTP server connectivity."""
        if not self.company:
            return False, "Company name required for Tally connection"
        # In production: POST simple XML request to http://{host}:{port}
        # and check for valid response
        return True, f"Ready to connect to Tally at {self.host}:{self.port} ({self.company})"

    def fetch_invoices(self, since: Optional[date] = None,
                       invoice_ids: list[str] = None,
                       limit: int = 100) -> list[ERPInvoice]:
        """
        Fetch vouchers from Tally via XML-over-HTTP.

        In production: POST TDL XML to http://{host}:{port}
        Parse response XML into voucher dicts.
        """
        # Production implementation would:
        # 1. Build TDL XML request with date filters
        # 2. POST to Tally HTTP server
        # 3. Parse XML response
        # 4. Convert each <VOUCHER> element to dict
        return []

    def map_invoice(self, erp_invoice: ERPInvoice) -> MappingResult:
        """Map Tally voucher to Aarama format."""
        raw = erp_invoice.raw_data
        fields = []
        warnings = []
        errors = []

        # ── Voucher Header ──
        voucher_no = safe_str(raw.get("VOUCHERNUMBER") or raw.get("voucher_number"))
        if not voucher_no:
            errors.append("Missing voucher number")

        voucher_date = safe_date(raw.get("DATE") or raw.get("date"))
        voucher_type = safe_str(raw.get("VOUCHERTYPENAME") or raw.get("voucher_type", "Sales"))
        type_code = TALLY_TYPE_MAP.get(voucher_type, "380")

        currency = safe_str(raw.get("CURRENCYNAME", "")).upper()
        if not currency or currency in ("₹", "INR"):
            currency = "AED"  # Default for UAE operations

        fields.append(MappedField("type_code", type_code, "VOUCHERTYPENAME", note=f"Tally type: {voucher_type}"))

        # ── Party (Buyer) from Ledger ──
        party_name = safe_str(
            raw.get("PARTYLEDGERNAME")
            or raw.get("party_name")
            or raw.get("PARTYNAME")
        )
        party_ledger = raw.get("PARTYLEDGER", {}) or raw.get("party_ledger", {})
        if isinstance(party_ledger, str):
            party_ledger = {"NAME": party_ledger}

        buyer_trn = _extract_trn(
            safe_str(party_ledger.get("INCOMETAXNUMBER")
                     or party_ledger.get("GSTIN")
                     or party_ledger.get("VATTIN")
                     or raw.get("buyer_trn", ""))
        )

        # Address from party ledger
        buyer_address = None
        addr_lines = party_ledger.get("ADDRESS.LIST", {})
        if isinstance(addr_lines, dict):
            addr_text = safe_str(addr_lines.get("ADDRESS", ""))
        elif isinstance(addr_lines, list):
            addr_text = ", ".join(safe_str(a) for a in addr_lines if a)
        else:
            addr_text = safe_str(raw.get("buyer_address", ""))

        if addr_text:
            emirate = _detect_emirate(addr_text)
            city = safe_str(party_ledger.get("CITY") or raw.get("buyer_city", ""))
            buyer_address = {
                "line1": addr_text.split(",")[0] if "," in addr_text else addr_text,
                "city": city or (addr_text.split(",")[-1].strip() if "," in addr_text else ""),
                "subdivision": emirate,
                "country_code": "AE",
            }

        # ── Seller (Company) ──
        company = raw.get("COMPANY", {}) or raw.get("company", {})
        seller_name = safe_str(company.get("NAME") or company.get("name") or self.company)
        seller_trn = _extract_trn(
            safe_str(company.get("INCOMETAXNUMBER")
                     or company.get("VATTIN")
                     or raw.get("seller_trn", ""))
        )

        seller_address = None
        company_addr = safe_str(company.get("ADDRESS", ""))
        if company_addr:
            s_emirate = _detect_emirate(company_addr)
            seller_address = {
                "line1": company_addr.split(",")[0] if "," in company_addr else company_addr,
                "city": safe_str(company.get("CITY", "")),
                "subdivision": s_emirate,
                "country_code": "AE",
            }

        # ── Inventory (Line Items) ──
        # Tally stores items in ALLINVENTORYENTRIES.LIST or INVENTORYENTRIES.LIST
        inv_entries = (
            raw.get("ALLINVENTORYENTRIES.LIST", [])
            or raw.get("INVENTORYENTRIES", [])
            or raw.get("inventory_entries", [])
            or raw.get("line_items", [])
        )
        if isinstance(inv_entries, dict):
            inv_entries = [inv_entries]

        lines = []
        running_net = Decimal("0")

        for idx, entry in enumerate(inv_entries):
            stock_name = safe_str(
                entry.get("STOCKITEMNAME")
                or entry.get("stock_item")
                or entry.get("name")
                or f"Item {idx + 1}"
            )

            qty = safe_decimal(
                entry.get("ACTUALQTY")
                or entry.get("BILLEDQTY")
                or entry.get("quantity"),
                "1"
            )
            # Tally often stores quantity as "10 Nos" — extract number
            if isinstance(qty, Decimal) and qty == Decimal("1"):
                qty_str = safe_str(entry.get("ACTUALQTY") or entry.get("BILLEDQTY", ""))
                match = re.match(r"([\d.]+)", qty_str)
                if match:
                    qty = safe_decimal(match.group(1), "1")

            rate = safe_decimal(entry.get("RATE") or entry.get("rate") or entry.get("price"))
            amount = safe_decimal(entry.get("AMOUNT") or entry.get("amount"))

            # Tally sometimes uses negative amounts for sales
            amount = abs(amount)
            if amount == Decimal("0") and rate > 0:
                amount = qty * rate
            if rate == Decimal("0") and amount > 0 and qty > 0:
                rate = amount / qty

            # UOM
            uom_raw = safe_str(entry.get("BASEUNITS") or entry.get("uom"), "Nos")
            uom = TALLY_UOM_MAP.get(uom_raw, uom_raw)
            if len(uom) > 3:
                uom = "EA"
                warnings.append(f"Line {idx + 1}: Unknown UOM '{uom_raw}', defaulting to EA")

            # Tax from duty ledger
            duty = entry.get("ACCOUNTINGALLOCATIONS.LIST", {})
            if isinstance(duty, list) and duty:
                duty = duty[0]
            tax_name = safe_str(
                duty.get("LEDGERNAME", "")
                if isinstance(duty, dict) else ""
            ) or safe_str(entry.get("tax_type", ""))
            vat_cat, vat_rate = TALLY_TAX_MAP.get(tax_name, ("S", "5"))

            # Tax percentage override
            tax_pct = entry.get("TAXRATE") or entry.get("tax_rate")
            if tax_pct is not None:
                vat_rate = str(safe_decimal(tax_pct, "5"))

            lines.append({
                "line_id": str(idx + 1),
                "quantity": str(qty),
                "quantity_uom": uom,
                "line_net_amount": str(amount),
                "item": {"name": stock_name, "description": stock_name},
                "price": {"net_price": str(rate), "base_quantity": "1", "gross_price": str(rate)},
                "vat_info": {"vat_category_code": vat_cat, "vat_rate": vat_rate},
            })
            running_net += amount

        if not lines:
            # Try ledger entries as fallback (service invoices without stock items)
            ledger_entries = raw.get("LEDGERENTRIES.LIST", []) or raw.get("ledger_entries", [])
            if isinstance(ledger_entries, dict):
                ledger_entries = [ledger_entries]

            for idx, le in enumerate(ledger_entries):
                le_name = safe_str(le.get("LEDGERNAME") or le.get("name", ""))
                le_amount = abs(safe_decimal(le.get("AMOUNT") or le.get("amount")))
                if le_amount > 0 and "vat" not in le_name.lower() and "tax" not in le_name.lower():
                    lines.append({
                        "line_id": str(idx + 1),
                        "quantity": "1",
                        "quantity_uom": "EA",
                        "line_net_amount": str(le_amount),
                        "item": {"name": le_name, "description": le_name},
                        "price": {"net_price": str(le_amount), "base_quantity": "1", "gross_price": str(le_amount)},
                        "vat_info": {"vat_category_code": "S", "vat_rate": "5"},
                    })
                    running_net += le_amount
                    warnings.append(f"Line {idx + 1} from ledger entry (no stock items)")

        if not lines:
            errors.append("No inventory entries or ledger entries found in voucher")

        # ── Totals ──
        total_amount = abs(safe_decimal(raw.get("AMOUNT") or raw.get("total")))
        vat_total = safe_decimal(raw.get("VAT_TOTAL") or raw.get("tax_total"))

        if vat_total == Decimal("0") and running_net > 0:
            est_tax = Decimal("0")
            for ln in lines:
                ln_net = Decimal(ln["line_net_amount"])
                ln_rate = Decimal(ln["vat_info"]["vat_rate"])
                est_tax += (ln_net * ln_rate / Decimal("100")).quantize(Decimal("0.01"))
            vat_total = est_tax
            warnings.append(f"VAT total estimated from line items: {vat_total}")

        if total_amount == Decimal("0"):
            total_amount = running_net + vat_total

        # ── Payment ──
        payment_mode = safe_str(raw.get("PAYMENTMODE") or raw.get("payment_mode", ""))
        payment_map = {"Cash": "10", "Cheque": "20", "Bank Transfer": "30", "Credit Card": "48"}
        payment_code = payment_map.get(payment_mode, "30")

        # ── Assemble ──
        invoice_data = {
            "invoice_number": voucher_no,
            "issue_date": voucher_date or "",
            "type_code": type_code,
            "currency_code": currency,
            "seller_name": seller_name,
            "seller_vat_id": seller_trn,
            "seller_legal_id": seller_trn,
            "seller_endpoint": seller_trn,
            "seller_endpoint_scheme": "0235",
            "buyer_name": party_name,
            "buyer_vat_id": buyer_trn,
            "buyer_endpoint": buyer_trn,
            "buyer_endpoint_scheme": "0235",
            "sum_line_net": str(running_net),
            "total_vat": str(vat_total),
            "total_excl_vat": str(running_net),
            "total_incl_vat": str(total_amount),
            "amount_due": str(total_amount),
            "payment_means_code": payment_code,
            "lines": lines,
        }

        due_dt = safe_date(raw.get("DUEDATE") or raw.get("due_date"))
        if due_dt:
            invoice_data["due_date"] = due_dt
        if seller_address:
            invoice_data["seller_address"] = seller_address
        if buyer_address:
            invoice_data["buyer_address"] = buyer_address

        custom_fields = self._apply_custom_mappings(raw, invoice_data)
        fields.extend(custom_fields)

        return MappingResult(
            erp_id=erp_invoice.erp_id,
            erp_number=voucher_no,
            invoice_data=invoice_data,
            fields=fields,
            warnings=warnings,
            errors=errors,
        )

    def push_status(self, erp_id: str, status: str,
                    validation_result: dict = None) -> bool:
        """Tally doesn't support external status updates easily.
        Would use TDL to add a custom field or remark."""
        return True

    def map_from_raw(self, raw_data: dict) -> MappingResult:
        """Convenience: map a raw Tally voucher dict directly."""
        erp_inv = ERPInvoice(
            erp_id=safe_str(raw_data.get("MASTERID") or raw_data.get("id", "")),
            erp_number=safe_str(raw_data.get("VOUCHERNUMBER") or raw_data.get("voucher_number", "")),
            raw_data=raw_data,
            provider=ERPProvider.TALLY_PRIME,
        )
        return self.map_invoice(erp_inv)
