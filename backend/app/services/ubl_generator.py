"""
UBL 2.1 XML Generator — PINT AE Compliant
============================================
Generates Invoice XML per:
  - OASIS UBL 2.1 (ISO 19845)
  - EN 16931 (European e-invoicing standard)
  - PINT AE (Pan-Industry Network Transaction — Arabian Edition)
  - UAE FTA Ministerial Decision 243/2024

Supports document types:
  - 380: Commercial Invoice
  - 381: Credit Note
  - 383: Debit Note

Output is ready for Peppol AS4 submission via ASP (Session 09-10).
"""
import uuid
import hashlib
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import Optional
from xml.sax.saxutils import escape as _xml_escape_base

def xml_escape(s: str) -> str:
    """Escape XML special characters including quotes."""
    return _xml_escape_base(s, {'"': '&quot;', "'": '&apos;'})


# ============================================================
# NAMESPACES
# ============================================================

UBL_NS = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
CN_NS = "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2"
CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
EXT = "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"

CUSTOMIZATION_ID = "urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0"
PROFILE_ID = "urn:fdc:peppol.eu:2017:poacc:billing:01:1.0"

# UAE Peppol participant ID scheme
PEPPOL_SCHEME_AE = "0230"  # UAE TRN scheme in Peppol

# Tax category codes per EN 16931
TAX_CATEGORIES = {
    "S": "Standard rate",
    "Z": "Zero rated",
    "E": "Exempt from tax",
    "O": "Not subject to VAT",
    "AE": "Reverse charge",
    "AA": "Standard rate additional",
}

# Self-billing customization and profile
CUSTOMIZATION_ID_SB = "urn:peppol:pint:selfbilling-1@ae-1"
PROFILE_ID_SB = "urn:peppol:bis:selfbilling"

FILS = Decimal("0.01")


# ============================================================
# DATA CONTRACT
# ============================================================

@dataclass
class PartyData:
    """Seller or buyer party information."""
    name: str
    trade_name: Optional[str] = None
    trn: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    emirate: Optional[str] = None
    country_code: str = "AE"
    postal_code: Optional[str] = None


@dataclass
class UBLLineData:
    """Line item for UBL generation."""
    line_number: int
    description: str
    item_code: Optional[str] = None
    unit_code: str = "EA"
    quantity: Decimal = Decimal("1")
    unit_price: Decimal = Decimal("0")
    line_total: Decimal = Decimal("0")
    vat_category: str = "S"
    vat_rate: Decimal = Decimal("5.00")
    vat_amount: Decimal = Decimal("0")
    discount_amount: Decimal = Decimal("0")
    discount_reason: Optional[str] = None


@dataclass
class UBLInvoiceData:
    """All data needed to generate UBL XML."""
    invoice_uuid: str
    invoice_number: str
    document_type_code: str  # 380, 381, 383, 389
    invoice_date: date
    due_date: Optional[date] = None
    tax_point_date: Optional[date] = None
    currency_code: str = "AED"
    exchange_rate: Optional[Decimal] = None
    note: Optional[str] = None

    seller: PartyData = field(default_factory=lambda: PartyData(name="Aarama Ventures LLP"))
    buyer: PartyData = field(default_factory=lambda: PartyData(name="Buyer"))

    subtotal: Decimal = Decimal("0")
    total_vat: Decimal = Decimal("0")
    total_amount: Decimal = Decimal("0")
    prepaid_amount: Decimal = Decimal("0")
    payable_amount: Optional[Decimal] = None

    lines: list[UBLLineData] = field(default_factory=list)

    # Payment info
    payment_means_code: str = "30"  # Bank transfer
    payment_id: Optional[str] = None
    bank_account: Optional[str] = None
    bank_bic: Optional[str] = None

    # Peppol delivery
    delivery_date: Optional[date] = None
    delivery_location: Optional[str] = None

    # Self-billing (type 389)
    is_self_billing: bool = False
    buyer_reference: Optional[str] = None
    contract_ref: Optional[str] = None
    preceding_invoice_ref: Optional[str] = None
    credit_note_reason: Optional[str] = None

    @classmethod
    def from_orm(cls, inv, tenant=None, vendor=None) -> "UBLInvoiceData":
        """Build from SQLAlchemy Invoice + Tenant + Vendor models."""
        seller = PartyData(name="Aarama Ventures LLP")
        if tenant:
            seller = PartyData(
                name=tenant.name, trade_name=tenant.trade_name,
                trn=tenant.trn, email=tenant.email, phone=tenant.phone,
                address_line1=tenant.address_line1, address_line2=tenant.address_line2,
                city=tenant.city, emirate=tenant.emirate,
                country_code=tenant.country_code, postal_code=tenant.postal_code,
            )

        buyer = PartyData(name=inv.buyer_name or "Unknown Buyer", trn=inv.buyer_trn)
        if vendor:
            buyer = PartyData(
                name=vendor.name, trade_name=vendor.trade_name,
                trn=vendor.trn, email=vendor.email, phone=vendor.phone,
                address_line1=vendor.address_line1, city=vendor.city,
                country_code=vendor.country_code,
            )

        lines = []
        for l in (inv.lines or []):
            lines.append(UBLLineData(
                line_number=l.line_number, description=l.description,
                item_code=l.item_code, unit_code=l.unit_code,
                quantity=l.quantity, unit_price=l.unit_price,
                line_total=l.line_total, vat_category=l.vat_category,
                vat_rate=l.vat_rate, vat_amount=l.vat_amount,
                discount_amount=l.discount_amount, discount_reason=l.discount_reason,
            ))

        return cls(
            invoice_uuid=str(inv.invoice_uuid),
            invoice_number=inv.invoice_number,
            document_type_code=inv.document_type_code,
            invoice_date=inv.invoice_date,
            due_date=inv.due_date,
            tax_point_date=inv.tax_point_date,
            currency_code=inv.currency_code,
            seller=seller, buyer=buyer,
            subtotal=inv.subtotal, total_vat=inv.total_vat,
            total_amount=inv.total_amount,
            lines=lines,
            is_self_billing=inv.document_type_code == "389",
        )


# ============================================================
# XML BUILDER
# ============================================================

class UBLBuilder:
    """Builds UBL 2.1 XML string from UBLInvoiceData."""

    def __init__(self, data: UBLInvoiceData):
        self.d = data
        self._parts: list[str] = []
        self._indent = 0

    def _w(self, line: str):
        """Write an indented line."""
        self._parts.append("  " * self._indent + line)

    def _open(self, tag: str, **attrs):
        attr_str = "".join(f' {k}="{xml_escape(str(v))}"' for k, v in attrs.items() if v is not None)
        self._w(f"<{tag}{attr_str}>")
        self._indent += 1

    def _close(self, tag: str):
        self._indent -= 1
        self._w(f"</{tag}>")

    def _elem(self, tag: str, value, **attrs):
        """Write a single element with text content."""
        if value is None:
            return
        attr_str = "".join(f' {k}="{xml_escape(str(v))}"' for k, v in attrs.items() if v is not None)
        self._w(f"<{tag}{attr_str}>{xml_escape(str(value))}</{tag}>")

    def _cbc(self, name: str, value, **attrs):
        self._elem(f"cbc:{name}", value, **attrs)

    def _amount(self, name: str, value: Decimal):
        """Currency-attributed amount element."""
        rounded = value.quantize(FILS, ROUND_HALF_UP)
        self._cbc(name, rounded, currencyID=self.d.currency_code)

    def build(self) -> str:
        """Generate complete UBL 2.1 XML."""
        d = self.d
        is_credit = d.document_type_code == "381"
        root_tag = "CreditNote" if is_credit else "Invoice"
        root_ns = CN_NS if is_credit else UBL_NS

        # XML declaration
        self._w('<?xml version="1.0" encoding="UTF-8"?>')

        # Root element with namespaces
        self._w(f'<{root_tag}')
        self._w(f'  xmlns="{root_ns}"')
        self._w(f'  xmlns:cac="{CAC}"')
        self._w(f'  xmlns:cbc="{CBC}"')
        self._w(f'  xmlns:ext="{EXT}">')
        self._indent = 1

        # ── Header ──
        cust_id = CUSTOMIZATION_ID_SB if d.is_self_billing else CUSTOMIZATION_ID
        prof_id = PROFILE_ID_SB if d.is_self_billing else PROFILE_ID
        self._cbc("CustomizationID", cust_id)
        self._cbc("ProfileID", prof_id)
        self._cbc("ID", d.invoice_number)
        self._cbc("IssueDate", _fmt_date(d.invoice_date))
        if d.due_date:
            self._cbc("DueDate", _fmt_date(d.due_date))
        if is_credit:
            self._cbc("CreditNoteTypeCode", d.document_type_code)
        else:
            self._cbc("InvoiceTypeCode", d.document_type_code)
        if d.note:
            self._cbc("Note", d.note)
        if d.tax_point_date:
            self._cbc("TaxPointDate", _fmt_date(d.tax_point_date))
        self._cbc("DocumentCurrencyCode", d.currency_code)
        if d.currency_code != "AED" and d.exchange_rate:
            self._cbc("TaxCurrencyCode", "AED")
        self._cbc("BuyerReference", d.invoice_number)

        # UUID extension
        self._open("cbc:UUID")
        self._indent -= 1
        self._parts[-1] = f"  <cbc:UUID>{d.invoice_uuid}</cbc:UUID>"

        # ── Seller Party ──
        self._build_party("cac:AccountingSupplierParty", d.seller, is_seller=True)

        # ── Buyer Party ──
        self._build_party("cac:AccountingCustomerParty", d.buyer, is_seller=False)

        # ── Delivery ──
        if d.delivery_date:
            self._open("cac:Delivery")
            self._cbc("ActualDeliveryDate", _fmt_date(d.delivery_date))
            self._close("cac:Delivery")

        # ── Payment Means ──
        self._open("cac:PaymentMeans")
        self._cbc("PaymentMeansCode", d.payment_means_code)
        if d.payment_id:
            self._cbc("PaymentID", d.payment_id)
        if d.bank_account:
            self._open("cac:PayeeFinancialAccount")
            self._cbc("ID", d.bank_account)
            if d.bank_bic:
                self._open("cac:FinancialInstitutionBranch")
                self._cbc("ID", d.bank_bic)
                self._close("cac:FinancialInstitutionBranch")
            self._close("cac:PayeeFinancialAccount")
        self._close("cac:PaymentMeans")

        # ── Tax Total ──
        self._build_tax_total()

        # ── Legal Monetary Total ──
        self._open("cac:LegalMonetaryTotal")
        self._amount("LineExtensionAmount", d.subtotal)
        self._amount("TaxExclusiveAmount", d.subtotal)
        self._amount("TaxInclusiveAmount", d.total_amount)
        if d.prepaid_amount > 0:
            self._amount("PrepaidAmount", d.prepaid_amount)
        payable = d.payable_amount if d.payable_amount is not None else d.total_amount - d.prepaid_amount
        self._amount("PayableAmount", payable)
        self._close("cac:LegalMonetaryTotal")

        # ── Line Items ──
        for line in d.lines:
            self._build_line(line, is_credit)

        # Close root
        self._indent = 0
        self._w(f"</{root_tag}>")

        return "\n".join(self._parts)

    def _build_party(self, wrapper: str, party: PartyData, is_seller: bool):
        """Build AccountingSupplierParty or AccountingCustomerParty."""
        self._open(wrapper)
        self._open("cac:Party")

        # Endpoint ID (Peppol participant)
        if party.trn:
            self._cbc("EndpointID", party.trn, schemeID=PEPPOL_SCHEME_AE)

        # Party name
        self._open("cac:PartyName")
        self._cbc("Name", party.trade_name or party.name)
        self._close("cac:PartyName")

        # Postal address
        self._open("cac:PostalAddress")
        if party.address_line1:
            self._cbc("StreetName", party.address_line1)
        if party.address_line2:
            self._cbc("AdditionalStreetName", party.address_line2)
        if party.city:
            self._cbc("CityName", party.city)
        if party.postal_code:
            self._cbc("PostalZone", party.postal_code)
        if party.emirate:
            self._cbc("CountrySubentity", party.emirate)
        self._open("cac:Country")
        self._cbc("IdentificationCode", party.country_code)
        self._close("cac:Country")
        self._close("cac:PostalAddress")

        # Tax scheme (TRN)
        if party.trn:
            self._open("cac:PartyTaxScheme")
            self._cbc("CompanyID", party.trn)
            self._open("cac:TaxScheme")
            self._cbc("ID", "VAT")
            self._close("cac:TaxScheme")
            self._close("cac:PartyTaxScheme")

        # Legal entity
        self._open("cac:PartyLegalEntity")
        self._cbc("RegistrationName", party.name)
        if party.trn:
            self._cbc("CompanyID", party.trn)
        self._close("cac:PartyLegalEntity")

        # Contact
        if party.email or party.phone:
            self._open("cac:Contact")
            if party.phone:
                self._cbc("Telephone", party.phone)
            if party.email:
                self._cbc("ElectronicMail", party.email)
            self._close("cac:Contact")

        self._close("cac:Party")
        self._close(wrapper)

    def _build_tax_total(self):
        """Build TaxTotal with subtotals grouped by VAT category + rate."""
        d = self.d
        self._open("cac:TaxTotal")
        self._amount("TaxAmount", d.total_vat)

        # Group lines by (vat_category, vat_rate)
        groups: dict[tuple[str, str], dict] = {}
        for l in d.lines:
            key = (l.vat_category, str(l.vat_rate))
            if key not in groups:
                groups[key] = {"taxable": Decimal("0"), "tax": Decimal("0"),
                               "cat": l.vat_category, "rate": l.vat_rate}
            groups[key]["taxable"] += l.line_total
            groups[key]["tax"] += l.vat_amount

        for g in groups.values():
            self._open("cac:TaxSubtotal")
            self._amount("TaxableAmount", g["taxable"])
            self._amount("TaxAmount", g["tax"])
            self._open("cac:TaxCategory")
            self._cbc("ID", g["cat"])
            self._cbc("Percent", g["rate"].quantize(Decimal("0.01")))
            self._open("cac:TaxScheme")
            self._cbc("ID", "VAT")
            self._close("cac:TaxScheme")
            self._close("cac:TaxCategory")
            self._close("cac:TaxSubtotal")

        self._close("cac:TaxTotal")

    def _build_line(self, line: UBLLineData, is_credit: bool):
        """Build an InvoiceLine or CreditNoteLine."""
        line_tag = "cac:CreditNoteLine" if is_credit else "cac:InvoiceLine"
        qty_tag = "CreditedQuantity" if is_credit else "InvoicedQuantity"

        self._open(line_tag)
        self._cbc("ID", str(line.line_number))
        self._cbc(qty_tag, line.quantity.quantize(Decimal("0.0001")), unitCode=line.unit_code)
        self._amount("LineExtensionAmount", line.line_total)

        # Allowance (discount)
        if line.discount_amount > 0:
            self._open("cac:AllowanceCharge")
            self._cbc("ChargeIndicator", "false")
            if line.discount_reason:
                self._cbc("AllowanceChargeReason", line.discount_reason)
            self._amount("Amount", line.discount_amount)
            self._close("cac:AllowanceCharge")

        # Item
        self._open("cac:Item")
        self._cbc("Description", line.description)
        self._cbc("Name", line.description[:100])

        if line.item_code:
            self._open("cac:CommodityClassification")
            self._cbc("ItemClassificationCode", line.item_code, listID="HSN")
            self._close("cac:CommodityClassification")

        # Classified tax category
        self._open("cac:ClassifiedTaxCategory")
        self._cbc("ID", line.vat_category)
        self._cbc("Percent", line.vat_rate.quantize(Decimal("0.01")))
        self._open("cac:TaxScheme")
        self._cbc("ID", "VAT")
        self._close("cac:TaxScheme")
        self._close("cac:ClassifiedTaxCategory")

        self._close("cac:Item")

        # Price
        self._open("cac:Price")
        self._amount("PriceAmount", line.unit_price)
        self._close("cac:Price")

        self._close(line_tag)


# ============================================================
# HELPERS
# ============================================================

def _fmt_date(d: date) -> str:
    """Format date as YYYY-MM-DD per UBL."""
    return d.isoformat()


def generate_ubl(data: UBLInvoiceData) -> str:
    """Generate UBL 2.1 XML string from invoice data."""
    builder = UBLBuilder(data)
    return builder.build()


def generate_xml_hash(xml: str) -> str:
    """SHA-256 hash of the XML for crypto stamp / integrity check."""
    return hashlib.sha256(xml.encode("utf-8")).hexdigest()


def validate_ubl_structure(xml: str) -> list[str]:
    """
    Basic structural validation of generated UBL XML.
    Returns list of error messages (empty = valid).
    Not a full XSD validation — that requires lxml + schema files.
    """
    errors = []

    if not xml.startswith('<?xml'):
        errors.append("Missing XML declaration")

    required_elements = [
        "cbc:CustomizationID",
        "cbc:ProfileID",
        "cbc:ID",
        "cbc:IssueDate",
        "cbc:DocumentCurrencyCode",
        "cac:AccountingSupplierParty",
        "cac:AccountingCustomerParty",
        "cac:TaxTotal",
        "cac:LegalMonetaryTotal",
    ]

    for elem in required_elements:
        if elem not in xml:
            errors.append(f"Missing required element: {elem}")

    # Must have at least one line
    if "cac:InvoiceLine" not in xml and "cac:CreditNoteLine" not in xml:
        errors.append("No line items found")

    # Check for well-formed XML (basic bracket matching)
    open_tags = xml.count("<") - xml.count("</") - xml.count("/>")
    close_tags = xml.count("</")
    # Rough check — not exact due to processing instructions and self-closing
    if abs(open_tags - close_tags) > 5:
        errors.append(f"Possible malformed XML: open~{open_tags} close~{close_tags}")

    return errors


# ============================================================
# CONVENIENCE: ORM -> UBL XML in one call
# ============================================================

def generate_ubl_from_orm(invoice, tenant=None, vendor=None) -> tuple[str, str]:
    """
    Generate UBL XML and hash from ORM Invoice model.
    
    Args:
        invoice: SQLAlchemy Invoice model (with lines loaded)
        tenant: Optional Tenant model (for seller info)
        vendor: Optional Vendor model (for buyer info)
    
    Returns:
        (xml_string, sha256_hash)
    """
    data = UBLInvoiceData.from_orm(invoice, tenant=tenant, vendor=vendor)
    xml = generate_ubl(data)
    xml_hash = generate_xml_hash(xml)
    return xml, xml_hash
