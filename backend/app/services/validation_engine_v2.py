"""
PINT AE Validation Engine v2.1
================================
Complete PINT AE specification implementation per:
  - OpenPeppol PINT AE v1.0.1 (June 2025)
  - Ministerial Decision No. 243/244 of 2025
  - UAE FTA e-Invoicing requirements

Rule categories:
  - IBR-xxx    : Shared PINT rules (structure, cardinality, format)
  - IBR-xxx-AE : UAE jurisdiction-specific rules
  - ALIGNED-IBRP-xxx : Aligned PINT rules (VAT category, arithmetic)
  - CL-xxx     : Code list validation (UNECE/ISO)
  - SB-xxx     : Self-billing rules (type 389)

Supports: Invoice (380), Credit Note (381), Debit Note (383),
          Out-of-scope (81), Self-billing (389)

v2.1: Self-billing, UNECE code lists, from_orm(), state machine, ValidationOutcome
"""
import re
import uuid
from datetime import datetime, date, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any

# ============================================================
# ENUMS & CONSTANTS
# ============================================================

class RuleCategory(str, Enum):
    PINT_SHARED = "PINT"
    PINT_AE = "PINT-AE"
    ALIGNED = "ALIGNED"

class Severity(str, Enum):
    FATAL = "FATAL"      # Invoice cannot proceed
    ERROR = "ERROR"      # Must fix before submission
    WARNING = "WARNING"  # Should fix, won't block

class VATCategory(str, Enum):
    STANDARD = "S"          # Standard rated (5%)
    ZERO = "Z"              # Zero rated
    EXEMPT = "E"            # Exempt from VAT
    REVERSE_CHARGE = "AE"   # VAT reverse charge
    NOT_SUBJECT = "O"       # Not subject to VAT
    STD_ADDITIONAL = "AA"   # Standard rate additional VAT (margin scheme)

# UAE Emirates subdivision codes
UAE_SUBDIVISIONS = {"AUH", "DXB", "SHJ", "UAQ", "FUJ", "AJM", "RAK"}

# Valid doc types per PINT AE (includes 389 self-billing)
VALID_DOC_TYPES = {"380", "381", "383", "81", "389"}

# Self-billing types
SELF_BILLING_TYPES = {"389"}

# TRN: 15 digits, starts with 1, ends with 03
TRN_PATTERN = re.compile(r"^1\d{12}03$")

# TIN: 10 digits, starts with 1
TIN_PATTERN = re.compile(r"^1\d{9}$")

# Transaction type: 8 chars of 0/1
TRANSACTION_TYPE_PATTERN = re.compile(r"^[01]{8}$")

# ISO 4217 currencies — comprehensive
VALID_CURRENCIES = {
    "AED", "AFN", "ALL", "AMD", "ANG", "AOA", "ARS", "AUD", "AWG", "AZN",
    "BAM", "BBD", "BDT", "BGN", "BHD", "BIF", "BMD", "BND", "BOB", "BRL",
    "BSD", "BTN", "BWP", "BYN", "BZD", "CAD", "CDF", "CHF", "CLP", "CNY",
    "COP", "CRC", "CUP", "CVE", "CZK", "DJF", "DKK", "DOP", "DZD", "EGP",
    "ERN", "ETB", "EUR", "FJD", "FKP", "GBP", "GEL", "GHS", "GIP", "GMD",
    "GNF", "GTQ", "GYD", "HKD", "HNL", "HRK", "HTG", "HUF", "IDR", "ILS",
    "INR", "IQD", "IRR", "ISK", "JMD", "JOD", "JPY", "KES", "KGS", "KHR",
    "KMF", "KPW", "KRW", "KWD", "KYD", "KZT", "LAK", "LBP", "LKR", "LRD",
    "LSL", "LYD", "MAD", "MDL", "MGA", "MKD", "MMK", "MNT", "MOP", "MRU",
    "MUR", "MVR", "MWK", "MXN", "MYR", "MZN", "NAD", "NGN", "NIO", "NOK",
    "NPR", "NZD", "OMR", "PAB", "PEN", "PGK", "PHP", "PKR", "PLN", "PYG",
    "QAR", "RON", "RSD", "RUB", "RWF", "SAR", "SBD", "SCR", "SDG", "SEK",
    "SGD", "SHP", "SLE", "SOS", "SRD", "SSP", "STN", "SVC", "SYP", "SZL",
    "THB", "TJS", "TMT", "TND", "TOP", "TRY", "TTD", "TWD", "TZS", "UAH",
    "UGX", "USD", "UYU", "UZS", "VES", "VND", "VUV", "WST", "XAF", "XCD",
    "XOF", "XPF", "YER", "ZAR", "ZMW", "ZWL",
}

# UNECE Recommendation 20 — Unit of Measure Codes (common subset)
VALID_UOM_CODES = {
    "EA", "C62", "H87", "KGM", "GRM", "MGM", "TNE", "LBR", "ONZ",
    "MTR", "CMT", "MMT", "KMT", "INH", "FOT", "YRD",
    "MTK", "CMK", "FTK", "LTR", "MLT", "MTQ", "GLL",
    "HUR", "MIN", "SEC", "DAY", "MON", "ANN",
    "KWH", "MWH", "WHR", "SET", "PR", "PK", "BX", "CT", "RL",
    "ST", "BA", "BG", "BO", "CL", "DZ", "CS", "PA", "LS", "ACR",
    "XRO", "XBX", "XCT", "XPK", "XPA", "XSA", "XBC",
    "E36", "E34", "4L", "NMP", "KT", "DR",
}

# ISO 3166-1 alpha-2 country codes
VALID_COUNTRY_CODES = {
    "AD", "AE", "AF", "AG", "AI", "AL", "AM", "AO", "AQ", "AR", "AS", "AT",
    "AU", "AW", "AX", "AZ", "BA", "BB", "BD", "BE", "BF", "BG", "BH", "BI",
    "BJ", "BL", "BM", "BN", "BO", "BQ", "BR", "BS", "BT", "BV", "BW", "BY",
    "BZ", "CA", "CC", "CD", "CF", "CG", "CH", "CI", "CK", "CL", "CM", "CN",
    "CO", "CR", "CU", "CV", "CW", "CX", "CY", "CZ", "DE", "DJ", "DK", "DM",
    "DO", "DZ", "EC", "EE", "EG", "EH", "ER", "ES", "ET", "FI", "FJ", "FK",
    "FM", "FO", "FR", "GA", "GB", "GD", "GE", "GF", "GG", "GH", "GI", "GL",
    "GM", "GN", "GP", "GQ", "GR", "GS", "GT", "GU", "GW", "GY", "HK", "HM",
    "HN", "HR", "HT", "HU", "ID", "IE", "IL", "IM", "IN", "IO", "IQ", "IR",
    "IS", "IT", "JE", "JM", "JO", "JP", "KE", "KG", "KH", "KI", "KM", "KN",
    "KP", "KR", "KW", "KY", "KZ", "LA", "LB", "LC", "LI", "LK", "LR", "LS",
    "LT", "LU", "LV", "LY", "MA", "MC", "MD", "ME", "MF", "MG", "MH", "MK",
    "ML", "MM", "MN", "MO", "MP", "MQ", "MR", "MS", "MT", "MU", "MV", "MW",
    "MX", "MY", "MZ", "NA", "NC", "NE", "NF", "NG", "NI", "NL", "NO", "NP",
    "NR", "NU", "NZ", "OM", "PA", "PE", "PF", "PG", "PH", "PK", "PL", "PM",
    "PN", "PR", "PS", "PT", "PW", "PY", "QA", "RE", "RO", "RS", "RU", "RW",
    "SA", "SB", "SC", "SD", "SE", "SG", "SH", "SI", "SJ", "SK", "SL", "SM",
    "SN", "SO", "SR", "SS", "ST", "SV", "SX", "SY", "SZ", "TC", "TD", "TF",
    "TG", "TH", "TJ", "TK", "TL", "TM", "TN", "TO", "TR", "TT", "TV", "TW",
    "TZ", "UA", "UG", "UM", "US", "UY", "UZ", "VA", "VC", "VE", "VG", "VI",
    "VN", "VU", "WF", "WS", "YE", "YT", "ZA", "ZM", "ZW",
}

# EAS (Electronic Address Scheme) identifiers
VALID_EAS_CODES = {
    "0002", "0007", "0009", "0010", "0011", "0012", "0013", "0014",
    "0060", "0088", "0096", "0097", "0106", "0130", "0135", "0142",
    "0151", "0183", "0184", "0190", "0191", "0192", "0193", "0194",
    "0195", "0196", "0198", "0199", "0200", "0201", "0202", "0204",
    "0208", "0209", "0210", "0211", "0212", "0213", "0215", "0216",
    "0230", "0235",
}

# UNECE 5189 — Allowance reason codes
VALID_ALLOWANCE_REASON_CODES = {
    "41", "42", "60", "62", "63", "64", "65", "66", "67", "68",
    "70", "71", "88", "95", "100", "102", "103", "104", "105",
}

# UNECE 7161 — Charge reason codes
VALID_CHARGE_REASON_CODES = {
    "AA", "AAA", "AAC", "AAD", "AAE", "AAF", "AAH", "AAI",
    "AAS", "AAT", "AAV", "AAW", "AAX", "ABK", "ABL",
    "FC", "FI", "LA", "PC",
}

# Valid VAT category codes per PINT AE
VALID_TAX_CATEGORIES = {"S", "Z", "E", "AE", "O", "AA"}

# Credit note reason codes
VALID_CN_REASONS = {
    "VD", "GR", "QD", "PD", "OC", "FC", "IC", "PS", "OT",
}

# Frequency of billing codes
VALID_BILLING_FREQ = {
    "DAILY", "WEEKLY", "BIWEEKLY", "MONTHLY", "BIMONTHLY",
    "QUARTERLY", "HALFYEARLY", "ANNUALLY", "OTHERS",
}

# Payment means codes used in AE
VALID_PAYMENT_MEANS = {
    "10", "20", "30", "42", "48", "49", "57", "58",
}

FILS = Decimal("0.01")
SIX_DECIMALS = Decimal("0.000001")

# ============================================================
# DATA CONTRACTS
# ============================================================

@dataclass
class LineVATInfo:
    """IBG-30: Line VAT information."""
    vat_category_code: str       # IBT-151
    vat_rate: Optional[Decimal]  # IBT-152
    vat_line_amount_aed: Optional[Decimal] = None  # BTAE-08
    line_amount_aed: Optional[Decimal] = None       # BTAE-10
    exemption_reason_code: Optional[str] = None     # IBT-186
    goods_services_type: Optional[str] = None       # BTAE-09

@dataclass
class LineAllowance:
    """IBG-27: Invoice line allowance."""
    amount: Decimal              # IBT-136
    base_amount: Optional[Decimal] = None   # IBT-137
    percentage: Optional[Decimal] = None    # IBT-138
    reason: Optional[str] = None            # IBT-139
    reason_code: Optional[str] = None       # IBT-140

@dataclass
class LineCharge:
    """IBG-28: Invoice line charge."""
    amount: Decimal              # IBT-141
    base_amount: Optional[Decimal] = None   # IBT-142
    percentage: Optional[Decimal] = None    # IBT-143
    reason: Optional[str] = None            # IBT-144
    reason_code: Optional[str] = None       # IBT-145

@dataclass
class ItemInfo:
    """IBG-31: Item information."""
    name: str                    # IBT-153
    description: Optional[str] = None   # IBT-154
    standard_id: Optional[str] = None   # IBT-157
    standard_id_scheme: Optional[str] = None  # IBT-157-1
    classification_id: Optional[str] = None   # IBT-158
    classification_scheme: Optional[str] = None  # IBT-158-1

@dataclass
class PriceDetails:
    """IBG-29: Price details."""
    net_price: Decimal           # IBT-146
    base_quantity: Optional[Decimal] = None  # IBT-149
    base_quantity_uom: Optional[str] = None  # IBT-150
    gross_price: Optional[Decimal] = None    # IBT-148
    price_discount: Optional[Decimal] = None  # IBT-147

@dataclass
class LineData:
    """IBG-25: Invoice line."""
    line_id: str                          # IBT-126
    quantity: Decimal                     # IBT-129
    quantity_uom: str                     # IBT-130
    line_net_amount: Decimal              # IBT-131
    item: ItemInfo                        # IBG-31
    price: PriceDetails                   # IBG-29
    vat_info: Optional[LineVATInfo] = None  # IBG-30
    allowances: list[LineAllowance] = field(default_factory=list)  # IBG-27
    charges: list[LineCharge] = field(default_factory=list)        # IBG-28
    period_start: Optional[date] = None   # IBT-134
    period_end: Optional[date] = None     # IBT-135
    object_id: Optional[str] = None       # IBT-128
    despatch_ref: Optional[str] = None    # IBT-184

@dataclass
class Address:
    """Shared address structure."""
    line1: Optional[str] = None
    line2: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    subdivision: Optional[str] = None
    country_code: Optional[str] = None

@dataclass
class DocAllowance:
    """IBG-20: Document level allowance."""
    amount: Decimal                # IBT-092
    vat_category_code: str         # IBT-095
    vat_rate: Optional[Decimal] = None     # IBT-096
    base_amount: Optional[Decimal] = None  # IBT-093
    percentage: Optional[Decimal] = None   # IBT-094
    reason: Optional[str] = None           # IBT-097
    reason_code: Optional[str] = None      # IBT-098
    exemption_reason_code: Optional[str] = None  # IBT-196

@dataclass
class DocCharge:
    """IBG-21: Document level charge."""
    amount: Decimal                # IBT-099
    vat_category_code: str         # IBT-102
    vat_rate: Optional[Decimal] = None     # IBT-103
    base_amount: Optional[Decimal] = None  # IBT-100
    percentage: Optional[Decimal] = None   # IBT-101
    reason: Optional[str] = None           # IBT-104
    reason_code: Optional[str] = None      # IBT-105
    exemption_reason_code: Optional[str] = None  # IBT-198

@dataclass
class VATBreakdown:
    """IBG-23: VAT breakdown."""
    category_code: str             # IBT-118
    rate: Optional[Decimal] = None # IBT-119
    taxable_amount: Decimal = Decimal("0")  # IBT-116
    tax_amount: Decimal = Decimal("0")      # IBT-117
    exemption_reason: Optional[str] = None  # IBT-120
    exemption_reason_code: Optional[str] = None  # IBT-121

@dataclass
class InvoiceData:
    """Complete invoice data contract per PINT AE semantic model."""
    # === Header (IBG-01) ===
    invoice_id: str                     # Internal ID
    invoice_number: str                 # IBT-001
    issue_date: Optional[date]          # IBT-002
    type_code: str                      # IBT-003 (380/381/383/81)
    currency_code: str                  # IBT-005
    tax_currency_code: Optional[str] = None  # IBT-006
    vat_point_date: Optional[date] = None    # IBT-007
    due_date: Optional[date] = None          # IBT-009
    buyer_reference: Optional[str] = None    # IBT-010
    project_ref: Optional[str] = None        # IBT-011
    contract_ref: Optional[str] = None       # IBT-012
    po_ref: Optional[str] = None             # IBT-013
    receiving_advice_ref: Optional[str] = None  # IBT-015
    despatch_advice_ref: Optional[str] = None   # IBT-016
    notes: Optional[str] = None              # IBT-022
    process_id: str = "urn:peppol:bis:billing"  # IBT-023
    spec_id: str = "urn:peppol:pint:billing-1@ae-1"  # IBT-024
    preceding_invoice_ref: Optional[str] = None  # IBT-025/IBG-03

    # === UAE-specific ===
    transaction_type_code: Optional[str] = None  # BTAE-02 (8-char 0/1 string)
    credit_note_reason: Optional[str] = None     # BTAE-03
    exchange_rate: Optional[Decimal] = None       # BTAE-04
    billing_frequency: Optional[str] = None       # BTAE-06
    beneficiary_id: Optional[str] = None          # BTAE-01
    total_amount_aed: Optional[Decimal] = None    # BTAE-20

    # === Seller (IBG-04) ===
    seller_name: Optional[str] = None            # IBT-027
    seller_trading_name: Optional[str] = None    # IBT-028
    seller_id: Optional[str] = None              # IBT-029
    seller_legal_id: Optional[str] = None        # IBT-030
    seller_legal_id_scheme: Optional[str] = None
    seller_legal_id_type: Optional[str] = None   # BTAE-15
    seller_vat_id: Optional[str] = None          # IBT-031
    seller_tax_reg_id: Optional[str] = None      # IBT-032
    seller_legal_info: Optional[str] = None      # IBT-033
    seller_endpoint: Optional[str] = None        # IBT-034
    seller_endpoint_scheme: Optional[str] = None # IBT-034-1
    seller_address: Address = field(default_factory=Address)  # IBG-05
    seller_passport_country: Optional[str] = None  # BTAE-18
    authority_name_seller: Optional[str] = None    # BTAE-12

    # === Buyer (IBG-08) ===
    buyer_name: Optional[str] = None             # IBT-044
    buyer_id: Optional[str] = None               # IBT-046
    buyer_legal_id: Optional[str] = None         # IBT-047
    buyer_legal_id_type: Optional[str] = None    # BTAE-16
    buyer_vat_id: Optional[str] = None           # IBT-048
    buyer_endpoint: Optional[str] = None         # IBT-049
    buyer_endpoint_scheme: Optional[str] = None  # IBT-049-1
    buyer_address: Address = field(default_factory=Address)  # IBG-08
    buyer_passport_country: Optional[str] = None  # BTAE-19
    authority_name_buyer: Optional[str] = None     # BTAE-11

    # === Principal (for disclosed agent billing) ===
    principal_id: Optional[str] = None           # BTAE-14

    # === Payee (IBG-10) ===
    payee_name: Optional[str] = None             # IBT-059
    payee_id: Optional[str] = None               # IBT-060
    payee_legal_id: Optional[str] = None         # IBT-061

    # === Tax Representative (IBG-11/12) ===
    tax_rep_name: Optional[str] = None           # IBT-062
    tax_rep_vat_id: Optional[str] = None         # IBT-063
    tax_rep_address: Optional[Address] = None    # IBG-12

    # === Delivery (IBG-13/15) ===
    delivery_date: Optional[date] = None         # IBT-072
    delivery_address: Optional[Address] = None   # IBG-15

    # === Invoicing Period (IBG-14) ===
    period_start: Optional[date] = None          # IBT-073
    period_end: Optional[date] = None            # IBT-074

    # === Payment (IBG-16) ===
    payment_means_code: Optional[str] = None     # IBT-081
    payment_terms: Optional[str] = None

    # === Totals (IBG-22) ===
    sum_line_net: Decimal = Decimal("0")         # IBT-106
    total_allowances: Decimal = Decimal("0")     # IBT-107
    total_charges: Decimal = Decimal("0")        # IBT-108
    total_excl_vat: Decimal = Decimal("0")       # IBT-109
    total_vat: Decimal = Decimal("0")            # IBT-110
    total_vat_accounting: Optional[Decimal] = None  # IBT-111
    total_incl_vat: Decimal = Decimal("0")       # IBT-112
    total_paid: Optional[Decimal] = None         # IBT-113
    amount_due: Decimal = Decimal("0")           # IBT-115

    # === Structures ===
    lines: list[LineData] = field(default_factory=list)
    doc_allowances: list[DocAllowance] = field(default_factory=list)
    doc_charges: list[DocCharge] = field(default_factory=list)
    vat_breakdowns: list[VATBreakdown] = field(default_factory=list)
    attachments: list[dict] = field(default_factory=list)  # IBG-24

    # === Pre-submission fields ===
    ubl_xml: Optional[str] = None
    crypto_stamp: Optional[str] = None

    @classmethod
    def from_dict(cls, d: dict) -> "InvoiceData":
        """Build from API request dict (simplified mapping)."""
        lines = []
        for i, ld in enumerate(d.get("lines", []), 1):
            item = ItemInfo(
                name=ld.get("item_name", ld.get("description", "")),
                description=ld.get("description"),
                standard_id=ld.get("item_code"),
                standard_id_scheme=ld.get("item_code_scheme"),
            )
            price = PriceDetails(
                net_price=Decimal(str(ld.get("unit_price", 0))),
                base_quantity=Decimal(str(ld.get("base_quantity", 1))),
                gross_price=Decimal(str(ld.get("gross_price", ld.get("unit_price", 0)))),
            )
            vat = LineVATInfo(
                vat_category_code=ld.get("vat_category", "S"),
                vat_rate=Decimal(str(ld.get("vat_rate", 5))) if ld.get("vat_rate") is not None else None,
                vat_line_amount_aed=Decimal(str(ld["vat_line_amount_aed"])) if ld.get("vat_line_amount_aed") else None,
                line_amount_aed=Decimal(str(ld["line_amount_aed"])) if ld.get("line_amount_aed") else None,
                goods_services_type=ld.get("goods_services_type"),
            )
            lines.append(LineData(
                line_id=str(ld.get("line_id", i)),
                quantity=Decimal(str(ld.get("quantity", 0))),
                quantity_uom=ld.get("uom", "EA"),
                line_net_amount=Decimal(str(ld.get("line_total", 0))),
                item=item, price=price, vat_info=vat,
            ))
        seller_addr = Address(**(d.get("seller_address", {}))) if d.get("seller_address") else Address()
        buyer_addr = Address(**(d.get("buyer_address", {}))) if d.get("buyer_address") else Address()
        return cls(
            invoice_id=d.get("invoice_id", str(d.get("id", ""))),
            invoice_number=d.get("invoice_number", ""),
            issue_date=d.get("invoice_date") or d.get("issue_date"),
            type_code=str(d.get("document_type_code", d.get("type_code", "380"))),
            currency_code=d.get("currency_code", "AED"),
            tax_currency_code=d.get("tax_currency_code"),
            seller_name=d.get("seller_name"),
            seller_vat_id=d.get("seller_trn") or d.get("seller_vat_id"),
            seller_tax_reg_id=d.get("seller_tax_reg_id"),
            seller_legal_id=d.get("seller_legal_id"),
            seller_endpoint=d.get("seller_endpoint"),
            seller_endpoint_scheme=d.get("seller_endpoint_scheme", "0235"),
            seller_address=seller_addr,
            buyer_name=d.get("buyer_name"),
            buyer_vat_id=d.get("buyer_trn") or d.get("buyer_vat_id"),
            buyer_legal_id=d.get("buyer_legal_id"),
            buyer_endpoint=d.get("buyer_endpoint"),
            buyer_endpoint_scheme=d.get("buyer_endpoint_scheme", "0235"),
            buyer_address=buyer_addr,
            transaction_type_code=d.get("transaction_type_code"),
            credit_note_reason=d.get("credit_note_reason"),
            exchange_rate=Decimal(str(d["exchange_rate"])) if d.get("exchange_rate") else None,
            sum_line_net=Decimal(str(d.get("subtotal", 0))),
            total_vat=Decimal(str(d.get("total_vat", 0))),
            total_incl_vat=Decimal(str(d.get("total_amount", 0))),
            total_excl_vat=Decimal(str(d.get("subtotal", 0))),
            amount_due=Decimal(str(d.get("amount_due", d.get("total_amount", 0)))),
            lines=lines,
            spec_id=d.get("spec_id", "urn:peppol:pint:billing-1@ae-1"),
            process_id=d.get("process_id", "urn:peppol:bis:billing"),
        )

    @classmethod
    def from_orm(cls, inv, tenant_trn: str = "100234567890003") -> "InvoiceData":
        """Build from SQLAlchemy Invoice model (backward compat with v1)."""
        lines = []
        for l in (inv.lines or []):
            item = ItemInfo(
                name=l.description[:100] if l.description else "",
                description=l.description,
                standard_id=getattr(l, 'item_code', None),
            )
            price = PriceDetails(
                net_price=l.unit_price,
                base_quantity=Decimal("1"),
                gross_price=l.unit_price + (l.discount_amount or Decimal("0")),
                price_discount=l.discount_amount or Decimal("0"),
            )
            vat = LineVATInfo(
                vat_category_code=l.vat_category,
                vat_rate=l.vat_rate,
            )
            lines.append(LineData(
                line_id=str(l.line_number),
                quantity=l.quantity,
                quantity_uom=getattr(l, 'unit_code', 'EA') or "EA",
                line_net_amount=l.line_total,
                item=item, price=price, vat_info=vat,
            ))
        raw = getattr(inv, 'raw_data', None) or {}
        seller_addr = Address(
            line1=raw.get("seller_address_line1"), city=raw.get("seller_city"),
            subdivision=raw.get("seller_emirate"), country_code=raw.get("seller_country", "AE"),
        )
        buyer_addr = Address(
            line1=raw.get("buyer_address_line1"), city=raw.get("buyer_city"),
            subdivision=raw.get("buyer_emirate"), country_code=raw.get("buyer_country", "AE"),
        )
        is_sb = inv.document_type_code == "389"
        return cls(
            invoice_id=str(inv.id),
            invoice_number=inv.invoice_number,
            issue_date=inv.invoice_date,
            type_code=inv.document_type_code,
            currency_code=inv.currency_code,
            seller_name=raw.get("seller_name", "Aarama Ventures LLP"),
            seller_vat_id=tenant_trn,
            seller_legal_id=raw.get("seller_legal_id", tenant_trn),
            seller_endpoint=raw.get("seller_endpoint", tenant_trn),
            seller_endpoint_scheme="0235",
            seller_address=seller_addr,
            buyer_name=inv.buyer_name,
            buyer_vat_id=inv.buyer_trn,
            buyer_endpoint=raw.get("buyer_endpoint", inv.buyer_trn),
            buyer_endpoint_scheme="0235",
            buyer_address=buyer_addr,
            due_date=inv.due_date,
            vat_point_date=getattr(inv, 'tax_point_date', None),
            transaction_type_code=raw.get("transaction_type_code"),
            credit_note_reason=raw.get("credit_note_reason"),
            preceding_invoice_ref=raw.get("preceding_invoice_ref"),
            exchange_rate=Decimal(str(raw["exchange_rate"])) if raw.get("exchange_rate") else None,
            sum_line_net=inv.subtotal, total_vat=inv.total_vat,
            total_incl_vat=inv.total_amount, total_excl_vat=inv.subtotal,
            amount_due=inv.total_amount,
            ubl_xml=inv.ubl_xml, crypto_stamp=inv.crypto_stamp,
            lines=lines,
            spec_id=("urn:peppol:pint:selfbilling-1@ae-1" if is_sb
                     else "urn:peppol:pint:billing-1@ae-1"),
            process_id=("urn:peppol:bis:selfbilling" if is_sb
                       else "urn:peppol:bis:billing"),
        )


# ============================================================
# VALIDATION RESULT
# ============================================================

@dataclass
class RuleResult:
    """Result of a single rule check."""
    rule_id: str
    rule_category: str
    passed: bool
    severity: str
    error_message: Optional[str] = None
    field_path: Optional[str] = None
    expected: Optional[str] = None
    actual: Optional[str] = None
    # Backward compat aliases for v1 validation_service
    @property
    def error_code(self) -> Optional[str]:
        return self.rule_id if not self.passed else None
    @property
    def expected_value(self) -> Optional[str]:
        return self.expected
    @property
    def actual_value(self) -> Optional[str]:
        return self.actual

@dataclass
class ValidationReport:
    """Complete validation output."""
    invoice_id: str
    engine_version: str = "2.1.0"
    validated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    results: list[RuleResult] = field(default_factory=list)
    passed: bool = False
    fatal_count: int = 0
    error_count: int = 0
    warning_count: int = 0
    total_rules: int = 0

    # Backward compat aliases for v1 validation_service
    @property
    def critical_failures(self) -> int:
        return self.fatal_count
    @property
    def high_failures(self) -> int:
        return self.error_count

    @property
    def failed_rules(self) -> list[RuleResult]:
        return [r for r in self.results if not r.passed]

    @property
    def next_state(self) -> str:
        if self.fatal_count > 0 or self.error_count > 0:
            return "EXCEPTION"
        return "VALIDATED"

    def summary(self) -> dict:
        return {
            "invoice_id": self.invoice_id,
            "engine_version": self.engine_version,
            "passed": self.passed,
            "total_rules": self.total_rules,
            "fatal_count": self.fatal_count,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "next_state": self.next_state,
            "failed_rules": [{"id": r.rule_id, "msg": r.error_message} for r in self.failed_rules],
        }


# ============================================================
# 14-STATE MACHINE (from v1 for integration)
# ============================================================

class InvoiceState(str, Enum):
    RECEIVED = "RECEIVED"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    EXCEPTION = "EXCEPTION"
    READY = "READY"
    SUBMITTED = "SUBMITTED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    APPEALED = "APPEALED"
    CANCELLED = "CANCELLED"
    AMENDED = "AMENDED"
    CREDIT_NOTED = "CREDIT_NOTED"
    ARCHIVED = "ARCHIVED"
    ERROR = "ERROR"

STATE_TRANSITIONS: dict[str, dict[str, str]] = {
    "RECEIVED":     {"VALIDATING": "validation_started", "CANCELLED": "manual_cancel", "ERROR": "system_error"},
    "VALIDATING":   {"VALIDATED": "validation_passed", "EXCEPTION": "validation_failed", "ERROR": "system_error"},
    "VALIDATED":    {"READY": "ubl_generated", "EXCEPTION": "manual_review", "CANCELLED": "manual_cancel"},
    "EXCEPTION":    {"VALIDATING": "revalidate", "CANCELLED": "manual_cancel", "REJECTED": "manual_reject"},
    "READY":        {"SUBMITTED": "asp_submitted", "CANCELLED": "manual_cancel"},
    "SUBMITTED":    {"ACCEPTED": "asp_accepted", "REJECTED": "asp_rejected", "ERROR": "asp_error"},
    "ACCEPTED":     {"ARCHIVED": "auto_archive", "CREDIT_NOTED": "credit_note_issued", "AMENDED": "amendment_issued"},
    "REJECTED":     {"APPEALED": "appeal_submitted", "VALIDATING": "retry_validation", "CANCELLED": "manual_cancel"},
    "APPEALED":     {"ACCEPTED": "appeal_accepted", "REJECTED": "appeal_rejected"},
    "AMENDED":      {"VALIDATING": "amendment_validate"},
    "CREDIT_NOTED": {"ARCHIVED": "auto_archive"},
    "CANCELLED":    {},
    "ARCHIVED":     {},
    "ERROR":        {"VALIDATING": "error_retry", "CANCELLED": "manual_cancel"},
}

TERMINAL_STATES = {"CANCELLED", "ARCHIVED"}

def can_transition(from_state: str, to_state: str) -> bool:
    return to_state in STATE_TRANSITIONS.get(from_state, {})

def get_trigger(from_state: str, to_state: str) -> Optional[str]:
    return STATE_TRANSITIONS.get(from_state, {}).get(to_state)

def get_allowed_transitions(from_state: str) -> list[dict]:
    allowed = STATE_TRANSITIONS.get(from_state, {})
    return [{"to_state": ts, "trigger": tr} for ts, tr in allowed.items()]

def is_terminal(state: str) -> bool:
    return state in TERMINAL_STATES


# ============================================================
# ORCHESTRATOR (ties validation + state machine + exceptions)
# ============================================================

@dataclass
class ValidationOutcome:
    """Full outcome of validation run — ready for API layer to persist."""
    report: ValidationReport
    new_state: str
    trigger: str
    exceptions_to_create: list[dict] = field(default_factory=list)
    state_transition_allowed: bool = True


def run_validation(inv: InvoiceData, current_state: str = "VALIDATING",
                   skip_peppol: bool = True) -> ValidationOutcome:
    """
    Full validation pipeline:
    1. Validate invoice against 140+ rules
    2. Determine next state from results
    3. Check state machine allows transition
    4. Build exception records for failures
    """
    validator = PINTAEValidator()
    report = validator.validate(inv)
    target_state = report.next_state

    if current_state != "VALIDATING":
        if not can_transition(current_state, "VALIDATING"):
            return ValidationOutcome(
                report=report, new_state=current_state,
                trigger="blocked", state_transition_allowed=False,
            )

    trigger = get_trigger("VALIDATING", target_state) or "validation_complete"

    exceptions = []
    if not report.passed:
        for r in report.failed_rules:
            if r.severity in (Severity.FATAL, Severity.ERROR, "FATAL", "ERROR"):
                exceptions.append({
                    "exception_type": r.rule_id,
                    "priority": "CRITICAL" if r.severity in (Severity.FATAL, "FATAL") else "HIGH",
                    "status": "OPEN",
                    "agent_action": "PENDING",
                    "details": {
                        "rule_id": r.rule_id,
                        "error_code": r.rule_id,
                        "error_message": r.error_message,
                        "field_path": r.field_path,
                        "expected": r.expected,
                        "actual": r.actual,
                    },
                })

    return ValidationOutcome(
        report=report, new_state=target_state, trigger=trigger,
        exceptions_to_create=exceptions, state_transition_allowed=True,
    )


# ============================================================
# VALIDATION ENGINE v2.1
# ============================================================

class PINTAEValidator:
    """
    Complete PINT AE validation engine.
    Implements ~140 rules from the official specification.
    Supports invoices, credit notes, debit notes, OOS, and self-billing.
    """

    def validate(self, inv: InvoiceData) -> ValidationReport:
        """Run all validation rules and produce report."""
        report = ValidationReport(invoice_id=inv.invoice_id)
        results = []

        # Shared PINT rules (IBR-001 to IBR-107)
        results.extend(self._shared_pint_rules(inv))
        # Code list validation (UNECE / ISO)
        results.extend(self._code_list_rules(inv))
        # AE jurisdiction rules (IBR-xxx-AE)
        results.extend(self._ae_jurisdiction_rules(inv))
        # Self-billing rules (type 389)
        if inv.type_code in SELF_BILLING_TYPES:
            results.extend(self._self_billing_rules(inv))
        # Aligned rules (VAT category arithmetic)
        results.extend(self._aligned_vat_rules(inv))

        report.results = results
        report.total_rules = len(results)
        report.fatal_count = sum(1 for r in results if not r.passed and r.severity == Severity.FATAL)
        report.error_count = sum(1 for r in results if not r.passed and r.severity == Severity.ERROR)
        report.warning_count = sum(1 for r in results if not r.passed and r.severity == Severity.WARNING)
        report.passed = report.fatal_count == 0 and report.error_count == 0
        return report

    def _ok(self, rule_id: str, cat: str, sev: str) -> RuleResult:
        return RuleResult(rule_id=rule_id, rule_category=cat, passed=True, severity=sev)

    def _fail(self, rule_id: str, cat: str, sev: str, msg: str,
              field_path: str = "", expected: str = "", actual: str = "") -> RuleResult:
        return RuleResult(rule_id=rule_id, rule_category=cat, passed=False, severity=sev,
                          error_message=msg, field_path=field_path, expected=expected, actual=actual)

    # ────────────────────────────────────────────────────────
    # SHARED PINT RULES (IBR-001 to IBR-107)
    # ────────────────────────────────────────────────────────
    def _shared_pint_rules(self, inv: InvoiceData) -> list[RuleResult]:
        P = RuleCategory.PINT_SHARED
        F, E, W = Severity.FATAL, Severity.ERROR, Severity.WARNING
        r = []

        # IBR-001: Must have spec identifier
        r.append(self._ok("IBR-001", P, F) if inv.spec_id else
                 self._fail("IBR-001", P, F, "Invoice MUST have Specification identifier (IBT-024)", "spec_id"))

        # IBR-002: Must have invoice number
        r.append(self._ok("IBR-002", P, F) if inv.invoice_number else
                 self._fail("IBR-002", P, F, "Invoice MUST have an Invoice number (IBT-001)", "invoice_number"))

        # IBR-003: Must have issue date
        r.append(self._ok("IBR-003", P, F) if inv.issue_date else
                 self._fail("IBR-003", P, F, "Invoice MUST have an Invoice issue date (IBT-002)", "issue_date"))

        # IBR-004: Must have type code
        r.append(self._ok("IBR-004", P, F) if inv.type_code else
                 self._fail("IBR-004", P, F, "Invoice MUST have an Invoice type code (IBT-003)", "type_code"))

        # IBR-004b: Type code from valid list
        if inv.type_code:
            r.append(self._ok("IBR-004b", P, F) if inv.type_code in VALID_DOC_TYPES else
                     self._fail("IBR-004b", P, F,
                                f"Document type code must be one of {VALID_DOC_TYPES}",
                                "type_code", str(VALID_DOC_TYPES), inv.type_code))

        # IBR-005: Must have currency code
        valid_curr = inv.currency_code and inv.currency_code in VALID_CURRENCIES
        r.append(self._ok("IBR-005", P, F) if valid_curr else
                 self._fail("IBR-005", P, F, "Invoice MUST have valid Invoice currency code (IBT-005)",
                            "currency_code", "Valid ISO 4217", inv.currency_code or ""))

        # IBR-006: Seller name
        r.append(self._ok("IBR-006", P, F) if inv.seller_name else
                 self._fail("IBR-006", P, F, "Invoice MUST contain Seller name (IBT-027)", "seller_name"))

        # IBR-007: Buyer name
        r.append(self._ok("IBR-007", P, F) if inv.buyer_name else
                 self._fail("IBR-007", P, F, "Invoice MUST contain Buyer name (IBT-044)", "buyer_name"))

        # IBR-008/009: Seller postal address with country code
        r.append(self._ok("IBR-008", P, E) if inv.seller_address.country_code else
                 self._fail("IBR-008", P, E, "Seller postal address MUST contain country code (IBT-040)", "seller_address"))

        # IBR-010/011: Buyer postal address with country code
        r.append(self._ok("IBR-010", P, E) if inv.buyer_address.country_code else
                 self._fail("IBR-010", P, E, "Buyer postal address MUST contain country code (IBT-055)", "buyer_address"))

        # IBR-012: Sum of line net amounts
        r.append(self._ok("IBR-012", P, F) if inv.sum_line_net is not None else
                 self._fail("IBR-012", P, F, "Invoice MUST have Sum of Invoice line net amount (IBT-106)"))

        # IBR-013: Total excl VAT
        r.append(self._ok("IBR-013", P, F) if inv.total_excl_vat is not None else
                 self._fail("IBR-013", P, F, "Invoice MUST have Invoice total amount without Tax (IBT-109)"))

        # IBR-014: Total incl VAT
        r.append(self._ok("IBR-014", P, F) if inv.total_incl_vat is not None else
                 self._fail("IBR-014", P, F, "Invoice MUST have Invoice total amount with Tax (IBT-112)"))

        # IBR-015: Amount due
        r.append(self._ok("IBR-015", P, F) if inv.amount_due is not None else
                 self._fail("IBR-015", P, F, "Invoice MUST have Amount due for payment (IBT-115)"))

        # IBR-016: At least one line
        r.append(self._ok("IBR-016", P, F) if inv.lines else
                 self._fail("IBR-016", P, F, "Invoice MUST have at least one Invoice line (IBG-25)", "lines"))

        # IBR-017: Payee name if payee different from seller
        if inv.payee_id and inv.payee_id != inv.seller_id:
            r.append(self._ok("IBR-017", P, E) if inv.payee_name else
                     self._fail("IBR-017", P, E, "Payee name MUST be provided if Payee differs from Seller"))

        # IBR-018/019/020: Tax representative
        if inv.tax_rep_name or inv.tax_rep_vat_id:
            r.append(self._ok("IBR-018", P, E) if inv.tax_rep_name else
                     self._fail("IBR-018", P, E, "Tax representative name MUST be provided"))
            r.append(self._ok("IBR-056", P, E) if inv.tax_rep_vat_id else
                     self._fail("IBR-056", P, E, "Tax representative Tax identifier MUST be provided"))
            if inv.tax_rep_address:
                r.append(self._ok("IBR-020", P, E) if inv.tax_rep_address.country_code else
                         self._fail("IBR-020", P, E, "Tax representative country code MUST be provided"))

        # Line-level shared rules
        for line in inv.lines:
            pfx = f"line[{line.line_id}]"
            # IBR-021: line id
            r.append(self._ok(f"IBR-021", P, E) if line.line_id else
                     self._fail("IBR-021", P, E, f"Line MUST have identifier", pfx))
            # IBR-022: quantity
            r.append(self._ok("IBR-022", P, E) if line.quantity is not None else
                     self._fail("IBR-022", P, E, f"Line MUST have quantity", pfx))
            # IBR-023: UOM
            r.append(self._ok("IBR-023", P, E) if line.quantity_uom else
                     self._fail("IBR-023", P, E, f"Line MUST have UOM code", pfx))
            # IBR-024: line net amount
            r.append(self._ok("IBR-024", P, E) if line.line_net_amount is not None else
                     self._fail("IBR-024", P, E, f"Line MUST have net amount", pfx))
            # IBR-025: item name
            r.append(self._ok("IBR-025", P, E) if line.item and line.item.name else
                     self._fail("IBR-025", P, E, f"Line MUST have Item name", pfx))
            # IBR-026: net price
            r.append(self._ok("IBR-026", P, E) if line.price and line.price.net_price is not None else
                     self._fail("IBR-026", P, E, f"Line MUST have Item net price", pfx))
            # IBR-027: net price non-negative
            if line.price and line.price.net_price is not None:
                r.append(self._ok("IBR-027", P, E) if line.price.net_price >= 0 else
                         self._fail("IBR-027", P, E, f"Item net price MUST NOT be negative", pfx))
            # IBR-028: gross price non-negative
            if line.price and line.price.gross_price is not None:
                r.append(self._ok("IBR-028", P, E) if line.price.gross_price >= 0 else
                         self._fail("IBR-028", P, E, f"Item gross price MUST NOT be negative", pfx))

        # IBR-029: Period dates consistency
        if inv.period_start and inv.period_end:
            r.append(self._ok("IBR-029", P, E) if inv.period_end >= inv.period_start else
                     self._fail("IBR-029", P, E, "Period end MUST be >= period start"))

        # IBR-049: Payment means code
        if inv.payment_means_code is not None or inv.due_date is not None:
            r.append(self._ok("IBR-049", P, E) if inv.payment_means_code else
                     self._fail("IBR-049", P, E, "Payment instruction MUST specify Payment means type code"))

        # IBR-053: Tax accounting currency requires IBT-111
        if inv.tax_currency_code:
            r.append(self._ok("IBR-053", P, E) if inv.total_vat_accounting is not None else
                     self._fail("IBR-053", P, E, "Tax accounting currency requires Invoice total Tax in accounting currency"))

        # IBR-062/063: Seller/buyer electronic address scheme
        if inv.seller_endpoint:
            r.append(self._ok("IBR-062", P, E) if inv.seller_endpoint_scheme else
                     self._fail("IBR-062", P, E, "Seller electronic address MUST have Scheme identifier"))
        if inv.buyer_endpoint:
            r.append(self._ok("IBR-063", P, E) if inv.buyer_endpoint_scheme else
                     self._fail("IBR-063", P, E, "Buyer electronic address MUST have Scheme identifier"))

        # IBR-073: Date format (validated at parse time, just check type)
        for dt_name, dt_val in [("issue_date", inv.issue_date), ("due_date", inv.due_date),
                                 ("vat_point_date", inv.vat_point_date)]:
            if dt_val is not None and not isinstance(dt_val, date):
                r.append(self._fail("IBR-073", P, E, f"Date {dt_name} MUST be formatted YYYY-MM-DD"))

        # IBR-076: Business process must be provided
        r.append(self._ok("IBR-076", P, E) if inv.process_id else
                 self._fail("IBR-076", P, E, "Business process (IBT-023) MUST be provided"))

        # IBR-077: Tax currency != invoice currency
        if inv.tax_currency_code:
            r.append(self._ok("IBR-077", P, E) if inv.tax_currency_code != inv.currency_code else
                     self._fail("IBR-077", P, E, "Tax accounting currency MUST differ from invoice currency"))

        # IBR-079: No empty elements (checked at XML level, skip here)

        # IBR-080/081: Electronic addresses
        r.append(self._ok("IBR-080", P, E) if inv.buyer_endpoint else
                 self._fail("IBR-080", P, E, "Buyer electronic address (IBT-049) MUST be provided"))
        r.append(self._ok("IBR-081", P, E) if inv.seller_endpoint else
                 self._fail("IBR-081", P, E, "Seller electronic address (IBT-034) MUST be provided"))

        # IBR-087: Base quantity > 0
        for line in inv.lines:
            if line.price and line.price.base_quantity is not None:
                r.append(self._ok("IBR-087", P, E) if line.price.base_quantity > 0 else
                         self._fail("IBR-087", P, E, f"Base quantity MUST be positive",
                                    f"line[{line.line_id}]"))

        # IBR-091: Amount due max 2 decimals
        if inv.amount_due is not None:
            dec_str = str(inv.amount_due)
            if '.' in dec_str and len(dec_str.split('.')[1]) > 2:
                r.append(self._fail("IBR-091", P, E, "Amount due MUST have max 2 decimals"))
            else:
                r.append(self._ok("IBR-091", P, E))

        return r

    # ────────────────────────────────────────────────────────
    # CODE LIST VALIDATION (UNECE / ISO)
    # ────────────────────────────────────────────────────────
    def _code_list_rules(self, inv: InvoiceData) -> list[RuleResult]:
        P = RuleCategory.PINT_SHARED
        E, W = Severity.ERROR, Severity.WARNING
        r = []

        # CL-001: UOM codes per UNECE Rec.20
        for line in inv.lines:
            if line.quantity_uom:
                r.append(self._ok("CL-001", P, W) if line.quantity_uom in VALID_UOM_CODES else
                         self._fail("CL-001", P, W,
                                    f"Unit of measure '{line.quantity_uom}' not in UNECE Rec.20",
                                    f"line[{line.line_id}].uom"))

        # CL-002: Payment means code
        if inv.payment_means_code:
            r.append(self._ok("CL-002", P, E) if inv.payment_means_code in VALID_PAYMENT_MEANS else
                     self._fail("CL-002", P, E, "Payment means code must be from UNECE 4461",
                                "payment_means_code"))

        # CL-003: Tax currency code
        if inv.tax_currency_code:
            r.append(self._ok("CL-003", P, E) if inv.tax_currency_code in VALID_CURRENCIES else
                     self._fail("CL-003", P, E, "Tax currency code must be valid ISO 4217",
                                "tax_currency_code"))

        # CL-004/005: EAS scheme identifiers
        if inv.seller_endpoint_scheme:
            r.append(self._ok("CL-004", P, W) if inv.seller_endpoint_scheme in VALID_EAS_CODES else
                     self._fail("CL-004", P, W, "Seller endpoint scheme must be valid EAS code"))
        if inv.buyer_endpoint_scheme:
            r.append(self._ok("CL-005", P, W) if inv.buyer_endpoint_scheme in VALID_EAS_CODES else
                     self._fail("CL-005", P, W, "Buyer endpoint scheme must be valid EAS code"))

        # CL-006: Allowance reason codes (UNECE 5189)
        for i, da in enumerate(inv.doc_allowances):
            if da.reason_code:
                r.append(self._ok("CL-006", P, W) if da.reason_code in VALID_ALLOWANCE_REASON_CODES else
                         self._fail("CL-006", P, W, "Allowance reason code not in UNECE 5189",
                                    f"doc_allowance[{i}]"))

        # CL-007: Charge reason codes (UNECE 7161)
        for i, dc in enumerate(inv.doc_charges):
            if dc.reason_code:
                r.append(self._ok("CL-007", P, W) if dc.reason_code in VALID_CHARGE_REASON_CODES else
                         self._fail("CL-007", P, W, "Charge reason code not in UNECE 7161",
                                    f"doc_charge[{i}]"))

        # CL-008: Country codes on addresses
        if inv.seller_address.country_code:
            r.append(self._ok("CL-008a", P, E) if inv.seller_address.country_code in VALID_COUNTRY_CODES else
                     self._fail("CL-008a", P, E, "Seller country code must be valid ISO 3166-1"))
        if inv.buyer_address.country_code:
            r.append(self._ok("CL-008b", P, E) if inv.buyer_address.country_code in VALID_COUNTRY_CODES else
                     self._fail("CL-008b", P, E, "Buyer country code must be valid ISO 3166-1"))

        return r

    # ────────────────────────────────────────────────────────
    # AE JURISDICTION RULES (IBR-xxx-AE)
    # ────────────────────────────────────────────────────────
    def _ae_jurisdiction_rules(self, inv: InvoiceData) -> list[RuleResult]:
        AE = RuleCategory.PINT_AE
        F, E, W = Severity.FATAL, Severity.ERROR, Severity.WARNING
        r = []
        is_credit = inv.type_code in ("381", "81")
        is_oos = inv.type_code == "81"  # Out of scope of VAT
        ttc = inv.transaction_type_code or "00000000"

        # IBR-132-AE: TRN format (15 alphanumeric, starts 1, ends 03)
        if inv.seller_vat_id:
            r.append(self._ok("IBR-132-AE", AE, F) if TRN_PATTERN.match(inv.seller_vat_id) else
                     self._fail("IBR-132-AE", AE, F,
                                "VAT identifier must be TRN: 15 digits, starting with 1, ending with 03",
                                "seller_vat_id", "1xxxxxxxxxxxxx03", inv.seller_vat_id))
        if inv.buyer_vat_id:
            r.append(self._ok("IBR-132-AE-B", AE, F) if TRN_PATTERN.match(inv.buyer_vat_id) else
                     self._fail("IBR-132-AE-B", AE, F,
                                "Buyer VAT identifier must be TRN: 15 digits, starting with 1, ending with 03",
                                "buyer_vat_id", "1xxxxxxxxxxxxx03", inv.buyer_vat_id))

        # IBR-134-AE: Seller VAT ID must be present (except OOS/CN-related)
        if not is_oos:
            r.append(self._ok("IBR-134-AE", AE, F) if inv.seller_vat_id else
                     self._fail("IBR-134-AE", AE, F,
                                "Seller VAT Identifier MUST be present (except out-of-scope)", "seller_vat_id"))

        # IBR-148-AE: Seller tax reg (TIN) format if present
        if inv.seller_tax_reg_id:
            r.append(self._ok("IBR-148-AE", AE, E) if TIN_PATTERN.match(inv.seller_tax_reg_id) else
                     self._fail("IBR-148-AE", AE, E,
                                "Seller TIN must be 10 digits starting with 1", "seller_tax_reg_id"))

        # IBR-177-AE: Either TIN or TRN must be present
        has_tax_id = inv.seller_vat_id or inv.seller_tax_reg_id
        r.append(self._ok("IBR-177-AE", AE, F) if has_tax_id else
                 self._fail("IBR-177-AE", AE, F,
                            "Either Seller VAT identifier or Seller tax registration must be present"))

        # IBR-135-AE: Buyer identifier or VAT ID required (non-export)
        is_export = len(ttc) >= 8 and ttc[7] == "1"
        if not is_export:
            has_buyer_id = inv.buyer_id or inv.buyer_vat_id
            if inv.buyer_endpoint_scheme == "0235" and inv.buyer_endpoint != "1XXXXXXXXX":
                r.append(self._ok("IBR-135-AE", AE, E) if has_buyer_id else
                         self._fail("IBR-135-AE", AE, E,
                                    "Buyer identifier or Buyer VAT identifier MUST be present (non-export)"))

        # IBR-140-AE: Tax accounting currency must be AED if present
        if inv.tax_currency_code:
            r.append(self._ok("IBR-140-AE", AE, E) if inv.tax_currency_code == "AED" else
                     self._fail("IBR-140-AE", AE, E,
                                "VAT accounting currency MUST be AED", "tax_currency_code"))

        # IBR-141-AE: VAT point date before issue date
        if inv.vat_point_date and inv.issue_date:
            r.append(self._ok("IBR-141-AE", AE, E) if inv.vat_point_date <= inv.issue_date else
                     self._fail("IBR-141-AE", AE, E,
                                "VAT point date should be before or equal to Invoice issue date"))

        # IBR-143-AE: Seller address required fields
        sa = inv.seller_address
        r.append(self._ok("IBR-143-AE", AE, E) if (sa.line1 and sa.city and sa.subdivision) else
                 self._fail("IBR-143-AE", AE, E,
                            "Seller address: line 1, city, and subdivision MUST be provided"))

        # IBR-144-AE: Buyer address required fields
        ba = inv.buyer_address
        r.append(self._ok("IBR-144-AE", AE, E) if (ba.line1 and ba.city and ba.subdivision) else
                 self._fail("IBR-144-AE", AE, E,
                            "Buyer address: line 1, city, and subdivision MUST be provided"))

        # IBR-128-AE: UAE subdivision codes
        for addr_name, addr in [("seller", sa), ("buyer", ba)]:
            if addr.country_code == "AE" and addr.subdivision:
                r.append(self._ok("IBR-128-AE", AE, E) if addr.subdivision in UAE_SUBDIVISIONS else
                         self._fail("IBR-128-AE", AE, E,
                                    f"{addr_name} subdivision must be valid UAE emirate code",
                                    f"{addr_name}_address.subdivision",
                                    "AUH/DXB/SHJ/UAQ/FUJ/AJM/RAK", addr.subdivision))

        # IBR-154-AE: Transaction type code format
        if inv.transaction_type_code:
            r.append(self._ok("IBR-154-AE", AE, E) if TRANSACTION_TYPE_PATTERN.match(inv.transaction_type_code) else
                     self._fail("IBR-154-AE", AE, E,
                                "Transaction type code must be 8 chars of 0/1", "transaction_type_code"))

        # IBR-159-AE: Exchange rate required if currency != AED
        if inv.currency_code != "AED":
            r.append(self._ok("IBR-159-AE", AE, E) if inv.exchange_rate else
                     self._fail("IBR-159-AE", AE, E,
                                "Exchange rate MUST be provided when currency is not AED"))

        # IBR-002-AE: Exchange rate max 6 decimals
        if inv.exchange_rate:
            dec_str = str(inv.exchange_rate)
            dec_places = len(dec_str.split('.')[1]) if '.' in dec_str else 0
            r.append(self._ok("IBR-002-AE", AE, E) if dec_places <= 6 else
                     self._fail("IBR-002-AE", AE, E, "Exchange rate max 6 decimal places"))

        # IBR-175-AE: When tax currency is AED and invoice currency differs
        if inv.tax_currency_code == "AED" and inv.currency_code != "AED":
            r.append(self._ok("IBR-175-AE", AE, E) if (inv.total_vat_accounting is not None and inv.total_amount_aed is not None) else
                     self._fail("IBR-175-AE", AE, E,
                                "Total VAT in AED and total amount in AED MUST be present when tax currency is AED"))

        # IBR-158-AE: Credit note reason code required for type 381
        if is_credit:
            r.append(self._ok("IBR-158-AE", AE, F) if inv.credit_note_reason else
                     self._fail("IBR-158-AE", AE, F,
                                "Credit note reason code MUST be provided for credit notes"))

        # IBR-001-AE: Credit note reason from valid code list
        if inv.credit_note_reason:
            r.append(self._ok("IBR-001-AE", AE, E) if inv.credit_note_reason in VALID_CN_REASONS else
                     self._fail("IBR-001-AE", AE, E,
                                "Credit note reason code must be from valid list",
                                "credit_note_reason", str(VALID_CN_REASONS), inv.credit_note_reason))

        # IBR-055-AE: Preceding invoice ref required for CN (except reason VD)
        if is_credit and inv.credit_note_reason != "VD":
            r.append(self._ok("IBR-055-AE", AE, E) if inv.preceding_invoice_ref else
                     self._fail("IBR-055-AE", AE, E,
                                "Preceding invoice reference MUST be present for credit notes (except VD)"))

        # IBR-124-AE: VAT point date NOT allowed for credit notes
        if is_credit and inv.vat_point_date:
            r.append(self._fail("IBR-124-AE", AE, E,
                                "VAT point date MUST not be present for credit notes"))

        # IBR-125-AE: Item description required
        for line in inv.lines:
            r.append(self._ok("IBR-125-AE", AE, E) if (line.item and line.item.description) else
                     self._fail("IBR-125-AE", AE, E,
                                "Item description MUST be provided", f"line[{line.line_id}]"))

        # IBR-126-AE: Base quantity and gross price required
        for line in inv.lines:
            if line.price:
                has_both = line.price.base_quantity is not None and line.price.gross_price is not None
                r.append(self._ok("IBR-126-AE", AE, E) if has_both else
                         self._fail("IBR-126-AE", AE, E,
                                    "Item price base quantity and gross price MUST be provided",
                                    f"line[{line.line_id}]"))

        # IBR-145-AE: Each line must have VAT category code
        for line in inv.lines:
            has_cat = line.vat_info and line.vat_info.vat_category_code
            r.append(self._ok("IBR-145-AE", AE, F) if has_cat else
                     self._fail("IBR-145-AE", AE, F,
                                "Each line MUST have Invoiced item VAT category code (IBT-151)",
                                f"line[{line.line_id}]"))

        # IBR-139-AE: Tax category codes from valid list
        for line in inv.lines:
            if line.vat_info and line.vat_info.vat_category_code:
                cat = line.vat_info.vat_category_code
                r.append(self._ok("IBR-139-AE", AE, E) if cat in VALID_TAX_CATEGORIES else
                         self._fail("IBR-139-AE", AE, E,
                                    f"Tax category code must be from valid list",
                                    f"line[{line.line_id}]", str(VALID_TAX_CATEGORIES), cat))

        # IBR-147-AE: Line net amount calculation
        for line in inv.lines:
            if line.price and line.price.net_price is not None and line.quantity is not None:
                bq = line.price.base_quantity or Decimal("1")
                expected = (line.quantity * line.price.net_price / bq).quantize(FILS, ROUND_HALF_UP)
                # Add charges, subtract allowances
                for ch in line.charges:
                    expected += ch.amount
                for al in line.allowances:
                    expected -= al.amount
                diff = abs(expected - line.line_net_amount)
                r.append(self._ok("IBR-147-AE", AE, F) if diff <= FILS else
                         self._fail("IBR-147-AE", AE, F,
                                    f"Line net amount calculation mismatch",
                                    f"line[{line.line_id}]", str(expected), str(line.line_net_amount)))

        # IBR-127-AE: Payment due date required when amount > 0
        is_deemed = len(ttc) >= 8 and ttc[1] == "1"
        if inv.amount_due and inv.amount_due > 0 and not is_credit and not is_deemed:
            r.append(self._ok("IBR-127-AE", AE, E) if inv.due_date else
                     self._fail("IBR-127-AE", AE, E,
                                "Payment due date MUST be present when amount due > 0"))

        # IBR-007-AE: FTZ requires beneficiary ID
        is_ftz = len(ttc) >= 8 and ttc[0] == "1"
        if is_ftz:
            r.append(self._ok("IBR-007-AE", AE, E) if inv.beneficiary_id else
                     self._fail("IBR-007-AE", AE, E,
                                "Beneficiary ID MUST be provided for Free Trade Zone transactions"))

        # IBR-137-AE: Principal ID for disclosed agent billing
        is_disclosed = len(ttc) >= 8 and ttc[5] == "1"
        if is_disclosed:
            r.append(self._ok("IBR-137-AE", AE, E) if inv.principal_id else
                     self._fail("IBR-137-AE", AE, E,
                                "Principal ID MUST be provided for Disclosed Agent billing"))

        # IBR-176-AE: Principal ID != Seller VAT ID for disclosed agent
        if is_disclosed and inv.principal_id and inv.seller_vat_id:
            r.append(self._ok("IBR-176-AE", AE, E) if inv.principal_id != inv.seller_vat_id else
                     self._fail("IBR-176-AE", AE, E,
                                "Principal ID and Seller VAT ID must differ for disclosed agent billing"))

        # IBR-138-AE: Invoicing period for summary invoices
        is_summary = len(ttc) >= 8 and ttc[3] == "1"
        if is_summary:
            r.append(self._ok("IBR-138-AE", AE, E) if (inv.period_start and inv.period_end) else
                     self._fail("IBR-138-AE", AE, E,
                                "Invoicing period MUST be provided for Summary invoices"))

        # IBR-103-AE: Reverse charge requires buyer VAT ID
        has_rc = any(l.vat_info and l.vat_info.vat_category_code == "AE" for l in inv.lines)
        if has_rc:
            r.append(self._ok("IBR-103-AE", AE, F) if inv.buyer_vat_id else
                     self._fail("IBR-103-AE", AE, F,
                                "Buyer VAT identifier MUST be provided for reverse charge invoices"))

        # IBR-150-AE/IBR-149-AE: Legal registration identifiers
        if inv.seller_endpoint_scheme == "0235":
            r.append(self._ok("IBR-150-AE", AE, E) if inv.seller_legal_id else
                     self._fail("IBR-150-AE", AE, E,
                                "Seller legal registration identifier MUST be provided when scheme is 0235"))

        # IBR-005-AE: Frequency of billing from valid list
        if inv.billing_frequency:
            r.append(self._ok("IBR-005-AE", AE, E) if inv.billing_frequency in VALID_BILLING_FREQ else
                     self._fail("IBR-005-AE", AE, E,
                                "Frequency of billing must be from valid code list"))

        # IBR-160-AE: "Others" frequency requires note
        if inv.billing_frequency == "OTHERS":
            r.append(self._ok("IBR-160-AE", AE, E) if inv.notes else
                     self._fail("IBR-160-AE", AE, E,
                                "Invoice note MUST be provided when frequency is 'Others'"))

        # IBR-123-AE: Line VAT info required (except OOS)
        if not is_oos:
            for line in inv.lines:
                r.append(self._ok("IBR-123-AE", AE, E) if line.vat_info else
                         self._fail("IBR-123-AE", AE, E,
                                    "Line VAT Information MUST be present", f"line[{line.line_id}]"))

        # E-commerce and export delivery address rules
        is_ecommerce = len(ttc) >= 8 and ttc[6] == "1"
        if is_ecommerce and inv.delivery_address:
            da = inv.delivery_address
            r.append(self._ok("IBR-142-AE", AE, E) if (da.line1 and da.city and da.subdivision) else
                     self._fail("IBR-142-AE", AE, E,
                                "Delivery address details MUST be provided for e-commerce"))

        if is_export and inv.delivery_address:
            da = inv.delivery_address
            r.append(self._ok("IBR-152-AE", AE, E) if (da.line1 and da.city and da.subdivision) else
                     self._fail("IBR-152-AE", AE, E,
                                "Delivery address details MUST be provided for exports"))
            if da.country_code:
                r.append(self._ok("IBR-152-AE-CC", AE, E) if da.country_code != "AE" else
                         self._fail("IBR-152-AE-CC", AE, E,
                                    "Export delivery country should not be AE"))

        return r

    # ────────────────────────────────────────────────────────
    # SELF-BILLING RULES (Type 389)
    # ────────────────────────────────────────────────────────
    def _self_billing_rules(self, inv: InvoiceData) -> list[RuleResult]:
        """Self-billing: buyer issues invoice on behalf of seller. PINT AE v1.0.1 §6.3."""
        AE = RuleCategory.PINT_AE
        F, E, W = Severity.FATAL, Severity.ERROR, Severity.WARNING
        r = []

        # SB-001: Spec ID must use self-billing variant
        valid_spec = inv.spec_id and inv.spec_id.startswith("urn:peppol:pint:selfbilling-1@ae-1")
        r.append(self._ok("SB-001", AE, F) if valid_spec else
                 self._fail("SB-001", AE, F,
                            "Self-billing MUST use selfbilling specification identifier",
                            "spec_id", "urn:peppol:pint:selfbilling-1@ae-1", inv.spec_id or ""))

        # SB-002: Process ID must be self-billing
        valid_proc = inv.process_id == "urn:peppol:bis:selfbilling"
        r.append(self._ok("SB-002", AE, F) if valid_proc else
                 self._fail("SB-002", AE, F,
                            "Self-billing MUST use selfbilling process identifier",
                            "process_id", "urn:peppol:bis:selfbilling", inv.process_id or ""))

        # SB-003/004: Both seller and buyer VAT IDs required
        r.append(self._ok("SB-003", AE, F) if inv.seller_vat_id else
                 self._fail("SB-003", AE, F, "Self-billing: Seller VAT ID MUST be present"))
        r.append(self._ok("SB-004", AE, F) if inv.buyer_vat_id else
                 self._fail("SB-004", AE, F, "Self-billing: Buyer VAT ID MUST be present"))

        # SB-005: Seller and Buyer must differ
        if inv.seller_vat_id and inv.buyer_vat_id:
            r.append(self._ok("SB-005", AE, E) if inv.seller_vat_id != inv.buyer_vat_id else
                     self._fail("SB-005", AE, E,
                                "Self-billing: Seller and Buyer must be different entities"))

        # SB-006: Buyer reference (agreement ID) required
        r.append(self._ok("SB-006", AE, E) if inv.buyer_reference else
                 self._fail("SB-006", AE, E,
                            "Self-billing: Buyer reference (agreement ID) MUST be provided"))

        # SB-007: Contract reference recommended
        r.append(self._ok("SB-007", AE, W) if inv.contract_ref else
                 self._fail("SB-007", AE, W,
                            "Self-billing: Contract reference SHOULD be provided"))

        # SB-008/009: Both parties need complete addresses
        sa, ba = inv.seller_address, inv.buyer_address
        r.append(self._ok("SB-008", AE, E) if (sa.line1 and sa.city and sa.country_code) else
                 self._fail("SB-008", AE, E, "Self-billing: Seller address must be complete"))
        r.append(self._ok("SB-009", AE, E) if (ba.line1 and ba.city and ba.country_code) else
                 self._fail("SB-009", AE, E, "Self-billing: Buyer address must be complete"))

        # SB-010/011: Both parties need legal registration
        r.append(self._ok("SB-010", AE, E) if inv.seller_legal_id else
                 self._fail("SB-010", AE, E, "Self-billing: Seller legal registration ID MUST be present"))
        r.append(self._ok("SB-011", AE, E) if inv.buyer_legal_id else
                 self._fail("SB-011", AE, E, "Self-billing: Buyer legal registration ID MUST be present"))

        return r

    # ────────────────────────────────────────────────────────
    # ALIGNED VAT RULES
    # ────────────────────────────────────────────────────────
    def _aligned_vat_rules(self, inv: InvoiceData) -> list[RuleResult]:
        AL = RuleCategory.ALIGNED
        F, E = Severity.FATAL, Severity.ERROR
        r = []

        # ALIGNED-IBRP-001-AE: Spec ID format
        valid_spec = inv.spec_id and (
            inv.spec_id.startswith("urn:peppol:pint:billing-1@ae-1") or
            inv.spec_id.startswith("urn:peppol:pint:selfbilling-1@ae-1"))
        r.append(self._ok("ALIGNED-001-AE", AL, F) if valid_spec else
                 self._fail("ALIGNED-001-AE", AL, F,
                            "Specification identifier must start with urn:peppol:pint:billing-1@ae-1",
                            "spec_id", "urn:peppol:pint:billing-1@ae-1", inv.spec_id or ""))

        # ALIGNED-IBRP-002-AE: Process ID format
        valid_proc = inv.process_id in ("urn:peppol:bis:billing", "urn:peppol:bis:selfbilling")
        r.append(self._ok("ALIGNED-002-AE", AL, F) if valid_proc else
                 self._fail("ALIGNED-002-AE", AL, F,
                            "Business process must be urn:peppol:bis:billing", "process_id"))

        # Collect line VAT categories
        line_cats = set()
        for l in inv.lines:
            if l.vat_info:
                line_cats.add(l.vat_info.vat_category_code)

        # Standard rated rules (S)
        if "S" in line_cats:
            # ALIGNED-IBRP-S-01: Must have S in breakdown
            has_s_bd = any(b.category_code == "S" for b in inv.vat_breakdowns)
            r.append(self._ok("ALIGNED-S-01", AL, F) if has_s_bd or not inv.vat_breakdowns else
                     self._fail("ALIGNED-S-01", AL, F,
                                "Standard rated lines require Standard rated VAT breakdown"))

            # ALIGNED-IBRP-S-05: Standard rate > 0
            for l in inv.lines:
                if l.vat_info and l.vat_info.vat_category_code == "S":
                    rate = l.vat_info.vat_rate
                    r.append(self._ok("ALIGNED-S-05", AL, E) if (rate and rate > 0) else
                             self._fail("ALIGNED-S-05", AL, E,
                                        "Standard rated items MUST have VAT rate > 0",
                                        f"line[{l.line_id}]"))

        # Zero rated rules (Z)
        if "Z" in line_cats:
            for l in inv.lines:
                if l.vat_info and l.vat_info.vat_category_code == "Z":
                    rate = l.vat_info.vat_rate
                    r.append(self._ok("ALIGNED-Z-05", AL, E) if (rate is not None and rate == 0) else
                             self._fail("ALIGNED-Z-05", AL, E,
                                        "Zero rated items MUST have VAT rate = 0",
                                        f"line[{l.line_id}]"))

        # Exempt rules (E)
        if "E" in line_cats:
            for l in inv.lines:
                if l.vat_info and l.vat_info.vat_category_code == "E":
                    rate = l.vat_info.vat_rate
                    r.append(self._ok("ALIGNED-E-05", AL, E) if (rate is not None and rate == 0) else
                             self._fail("ALIGNED-E-05", AL, E,
                                        "Exempt items MUST have VAT rate = 0",
                                        f"line[{l.line_id}]"))

        # Reverse charge rules (AE)
        if "AE" in line_cats:
            for l in inv.lines:
                if l.vat_info and l.vat_info.vat_category_code == "AE":
                    r.append(self._ok("ALIGNED-AE-05", AL, E) if l.vat_info.vat_rate is not None else
                             self._fail("ALIGNED-AE-05", AL, E,
                                        "Reverse charge items MUST have VAT rate present",
                                        f"line[{l.line_id}]"))
                    # IBR-162-AE: RC line VAT amount must be zero
                    if l.vat_info.vat_line_amount_aed is not None:
                        r.append(self._ok("IBR-162-AE", AL, E) if l.vat_info.vat_line_amount_aed == 0 else
                                 self._fail("IBR-162-AE", AL, E,
                                            "Reverse charge line VAT amount MUST be zero",
                                            f"line[{l.line_id}]"))

        # Not subject to VAT (O)
        if "O" in line_cats:
            for l in inv.lines:
                if l.vat_info and l.vat_info.vat_category_code == "O":
                    r.append(self._ok("ALIGNED-O-05", AL, E) if l.vat_info.vat_rate is None else
                             self._fail("ALIGNED-O-05", AL, E,
                                        "Not subject to VAT items MUST NOT have VAT rate",
                                        f"line[{l.line_id}]"))

        # VAT Breakdown arithmetic validation
        for bd in inv.vat_breakdowns:
            # ALIGNED-S-09: Standard rate tax = taxable * rate
            if bd.category_code == "S" and bd.rate is not None:
                expected_tax = (bd.taxable_amount * bd.rate / 100).quantize(FILS, ROUND_HALF_UP)
                diff = abs(expected_tax - bd.tax_amount)
                r.append(self._ok("ALIGNED-S-09", AL, F) if diff <= FILS else
                         self._fail("ALIGNED-S-09", AL, F,
                                    f"VAT tax amount mismatch in Standard rated breakdown",
                                    "vat_breakdown", str(expected_tax), str(bd.tax_amount)))

            # Zero/Exempt/Not-subject/RC: tax amount must be zero
            if bd.category_code in ("Z", "E", "O"):
                r.append(self._ok(f"ALIGNED-{bd.category_code}-09", AL, F) if bd.tax_amount == 0 else
                         self._fail(f"ALIGNED-{bd.category_code}-09", AL, F,
                                    f"VAT tax amount MUST be 0 for category {bd.category_code}"))
            if bd.category_code == "AE":
                r.append(self._ok("ALIGNED-AE-09", AL, F) if bd.tax_amount == 0 else
                         self._fail("ALIGNED-AE-09", AL, F,
                                    "Reverse charge VAT breakdown tax amount MUST be 0"))

        # Document level allowance/charge VAT rules
        for da in inv.doc_allowances:
            # ALIGNED-IBRP-032: Must have VAT category
            r.append(self._ok("ALIGNED-032", AL, E) if da.vat_category_code else
                     self._fail("ALIGNED-032", AL, E, "Doc allowance MUST have VAT category code"))
            # IBR-131-AE: Allowance amount = base * pct / 100
            if da.base_amount is not None and da.percentage is not None:
                expected = (da.base_amount * da.percentage / 100).quantize(FILS, ROUND_HALF_UP)
                r.append(self._ok("IBR-131-AE", AL, E) if abs(expected - da.amount) <= FILS else
                         self._fail("IBR-131-AE", AL, E, "Allowance amount calculation mismatch"))

        for dc in inv.doc_charges:
            r.append(self._ok("ALIGNED-037", AL, E) if dc.vat_category_code else
                     self._fail("ALIGNED-037", AL, E, "Doc charge MUST have VAT category code"))
            # IBR-146-AE: Charge amount = base * pct / 100
            if dc.base_amount is not None and dc.percentage is not None:
                expected = (dc.base_amount * dc.percentage / 100).quantize(FILS, ROUND_HALF_UP)
                r.append(self._ok("IBR-146-AE", AL, E) if abs(expected - dc.amount) <= FILS else
                         self._fail("IBR-146-AE", AL, E, "Charge amount calculation mismatch"))

        # ALIGNED-IBRP-004: Item net price = gross - discount
        for l in inv.lines:
            if l.price and l.price.gross_price is not None and l.price.price_discount is not None:
                expected = l.price.gross_price - l.price.price_discount
                r.append(self._ok("ALIGNED-004", AL, E) if abs(expected - l.price.net_price) <= FILS else
                         self._fail("ALIGNED-004", AL, E,
                                    "Item net price must equal gross - discount",
                                    f"line[{l.line_id}]"))

        # Global arithmetic: sum of line nets = IBT-106
        if inv.lines:
            calc_sum = sum(l.line_net_amount for l in inv.lines)
            diff = abs(calc_sum - inv.sum_line_net)
            r.append(self._ok("CALC-SUM-LINES", AL, F) if diff <= FILS else
                     self._fail("CALC-SUM-LINES", AL, F,
                                "Sum of line net amounts must equal IBT-106",
                                "sum_line_net", str(calc_sum), str(inv.sum_line_net)))

        # Total excl VAT = sum_line_net - allowances + charges
        calc_excl = inv.sum_line_net - inv.total_allowances + inv.total_charges
        diff = abs(calc_excl - inv.total_excl_vat)
        r.append(self._ok("CALC-TOTAL-EXCL", AL, F) if diff <= FILS else
                 self._fail("CALC-TOTAL-EXCL", AL, F,
                            "Total excl VAT calculation mismatch",
                            expected=str(calc_excl), actual=str(inv.total_excl_vat)))

        # Total incl VAT = total_excl + total_vat
        calc_incl = inv.total_excl_vat + inv.total_vat
        diff = abs(calc_incl - inv.total_incl_vat)
        r.append(self._ok("CALC-TOTAL-INCL", AL, F) if diff <= FILS else
                 self._fail("CALC-TOTAL-INCL", AL, F,
                            "Total incl VAT calculation mismatch",
                            expected=str(calc_incl), actual=str(inv.total_incl_vat)))

        return r


# ============================================================
# BACKWARD COMPATIBLE WRAPPER
# ============================================================

def validate_invoice(inv_data, skip_peppol: bool = True) -> ValidationReport:
    """API-compatible wrapper. Accepts dict, InvoiceData, or v1 InvoiceData."""
    if isinstance(inv_data, dict):
        invoice = InvoiceData.from_dict(inv_data)
    elif isinstance(inv_data, InvoiceData):
        invoice = inv_data
    else:
        # v1 InvoiceData — convert via attrs
        invoice = InvoiceData.from_dict({
            "invoice_id": getattr(inv_data, 'invoice_id', ''),
            "invoice_number": getattr(inv_data, 'invoice_number', ''),
            "document_type_code": getattr(inv_data, 'document_type_code', '380'),
            "invoice_date": getattr(inv_data, 'invoice_date', None),
            "currency_code": getattr(inv_data, 'currency_code', 'AED'),
            "subtotal": str(getattr(inv_data, 'subtotal', 0)),
            "total_vat": str(getattr(inv_data, 'total_vat', 0)),
            "total_amount": str(getattr(inv_data, 'total_amount', 0)),
            "seller_trn": getattr(inv_data, 'seller_trn', None),
            "buyer_trn": getattr(inv_data, 'buyer_trn', None),
            "buyer_name": getattr(inv_data, 'buyer_name', None),
        })
    validator = PINTAEValidator()
    return validator.validate(invoice)


# Keep old-style exports for existing tests
def validate(invoice_data) -> ValidationReport:
    """Accept either InvoiceData or dict."""
    if isinstance(invoice_data, dict):
        invoice_data = InvoiceData.from_dict(invoice_data)
    validator = PINTAEValidator()
    return validator.validate(invoice_data)
