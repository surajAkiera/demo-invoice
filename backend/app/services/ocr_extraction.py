"""
Aarama E-Invoicing — OCR / Document Intelligence (Session 12)
Extracts structured invoice data from scanned PDFs and images.

Providers:
  1. Azure Document Intelligence (cloud, prebuilt-invoice model)
  2. Tesseract OCR + regex extraction (local fallback)

Output: Standardised InvoiceExtraction dict ready for validation pipeline.
"""
import os
import re
import json
import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Optional
import subprocess
import tempfile


class OCRProvider(str, Enum):
    AZURE = "azure"
    TESSERACT = "tesseract"
    AUTO = "auto"


@dataclass
class OCRConfig:
    provider: OCRProvider = OCRProvider.AUTO
    azure_endpoint: str = ""
    azure_key: str = ""
    azure_model: str = "prebuilt-invoice"
    tesseract_lang: str = "eng+ara"  # English + Arabic for UAE
    confidence_threshold: float = 0.7

    @classmethod
    def from_env(cls) -> "OCRConfig":
        provider_str = os.getenv("OCR_PROVIDER", "auto").lower()
        provider = {
            "azure": OCRProvider.AZURE,
            "tesseract": OCRProvider.TESSERACT,
        }.get(provider_str, OCRProvider.AUTO)

        return cls(
            provider=provider,
            azure_endpoint=os.getenv("AZURE_DI_ENDPOINT", ""),
            azure_key=os.getenv("AZURE_DI_KEY", ""),
            tesseract_lang=os.getenv("TESSERACT_LANG", "eng+ara"),
            confidence_threshold=float(os.getenv("OCR_CONFIDENCE", "0.7")),
        )


@dataclass
class ExtractedField:
    """Single extracted field with confidence."""
    name: str
    value: str
    confidence: float = 0.0
    bounding_box: Optional[list] = None


@dataclass
class InvoiceExtraction:
    """Structured extraction result."""
    invoice_number: str = ""
    issue_date: str = ""
    due_date: str = ""
    seller_name: str = ""
    seller_trn: str = ""
    buyer_name: str = ""
    buyer_trn: str = ""
    currency_code: str = "AED"
    subtotal: str = "0"
    total_vat: str = "0"
    total_amount: str = "0"
    line_items: list = field(default_factory=list)

    # Metadata
    provider: str = ""
    raw_text: str = ""
    fields: list = field(default_factory=list)
    overall_confidence: float = 0.0
    processing_ms: int = 0
    document_hash: str = ""

    def to_validation_dict(self) -> dict:
        """Convert to dict matching SandboxValidationRequest format."""
        lines = []
        for item in self.line_items:
            lines.append({
                "description": item.get("description", ""),
                "quantity": item.get("quantity", "1"),
                "unit_price": item.get("unit_price", "0"),
                "line_net_amount": item.get("amount", "0"),
                "vat_info": {
                    "vat_category_code": "S",
                    "vat_rate": "5",
                },
            })

        return {
            "invoice_number": self.invoice_number,
            "issue_date": self.issue_date,
            "type_code": "380",
            "currency_code": self.currency_code,
            "seller_name": self.seller_name,
            "seller_vat_id": self.seller_trn,
            "buyer_name": self.buyer_name,
            "buyer_vat_id": self.buyer_trn,
            "sum_line_net": self.subtotal,
            "total_vat": self.total_vat,
            "total_incl_vat": self.total_amount,
            "lines": lines or [{
                "description": "Extracted line",
                "quantity": "1",
                "unit_price": self.subtotal,
                "line_net_amount": self.subtotal,
                "vat_info": {"vat_category_code": "S", "vat_rate": "5"},
            }],
        }


# ═══════════════════════════════════════════════════════════
# TESSERACT LOCAL PROVIDER
# ═══════════════════════════════════════════════════════════

# ── Amount regex fragment (handles Arabic-Indic numerals + commas) ──
_AMT = r"[0-9٠-٩]{1,3}(?:[,،]?[0-9٠-٩]{3})*(?:\.[0-9٠-٩]{2})"

# UAE TRN: 15 digits starting with 1. Also match with dashes/spaces for cleanup.
TRN_PATTERN = re.compile(r"\b(1\d{14})\b")
# Contextual TRN: after "TRN" / "VAT No" labels (catches formatted TRNs)
TRN_LABELED = re.compile(
    r"(?:TRN|Tax\s*Reg(?:istration)?(?:\s*No)?|VAT\s*(?:No|ID|Reg))[.:\s#-]*"
    r"([0-9]{3}[\s\-]?[0-9]{3}[\s\-]?[0-9]{3}[\s\-]?[0-9]{3}[\s\-]?[0-9]{3}|1\d{14})",
    re.IGNORECASE,
)

# Invoice number — 3 tiers of specificity
# Tier 1: labeled (strongest signal)
INV_LABELED = re.compile(
    r"(?:Tax\s*)?(?:Invoice|Inv)[\s]*(?:No|Number|Num|#|Ref)?[.:\s#-]*"
    r"([A-Z]{0,4}[\-/]?\d[\w\-/]{2,25})",
    re.IGNORECASE,
)
# Tier 2: common structured patterns (INV-XXXX, FA-2026-001, etc.)
INV_STRUCTURED = re.compile(
    r"\b((?:INV|FA|SI|TI|PI|DN|CN|SB|SO)[\-/]\d[\w\-/]{2,20})\b",
    re.IGNORECASE,
)
# Tier 3: fallback — any alphanumeric near "invoice"
INV_FALLBACK = re.compile(
    r"(?:Invoice|Inv|Bill)[\s\-:#]*([A-Z0-9][\w\-/]{2,25})", re.IGNORECASE
)

# Date patterns (various formats including Arabic)
DATE_PATTERN = re.compile(
    r"(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}|\d{4}[/\-\.]\d{1,2}[/\-\.]\d{1,2})"
)

# Amount patterns — labeled with currency/context
TOTAL_PATTERN = re.compile(
    r"(?:Grand\s*Total|Total\s*(?:Due|Amount|Incl(?:uding)?|Payable)|Amount\s*(?:Due|Payable)|المبلغ\s*الإجمالي)"
    rf"[\s:]*(?:AED|Dhs?|د\.إ)?\s*({_AMT})",
    re.IGNORECASE,
)
VAT_PATTERN = re.compile(
    r"(?:VAT\s*(?:Amount)?|Tax\s*(?:Amount)?|Value\s*Added\s*Tax|ضريبة\s*القيمة\s*المضافة)"
    rf"[\s:]*(?:AED|Dhs?|د\.إ)?\s*({_AMT})",
    re.IGNORECASE,
)
SUBTOTAL_PATTERN = re.compile(
    r"(?:Sub\s*[-\s]?total|Net\s*Amount|Taxable\s*Amount|Before\s*VAT|المبلغ\s*الخاضع)"
    rf"[\s:]*(?:AED|Dhs?|د\.إ)?\s*({_AMT})",
    re.IGNORECASE,
)
# Generic fallback amount (after AED/Dhs label)
AMOUNT_GENERIC = re.compile(
    rf"(?:AED|Dhs?|د\.إ)\s*({_AMT})", re.IGNORECASE
)

# Name extraction — after labeled fields
SELLER_NAME_PATTERN = re.compile(
    r"(?:Seller|Supplier|From|Vendor|Billed\s*By|المورد)[\s:]+([A-Z][A-Za-z\s&.,]{3,60}?)(?:\n|TRN|Address|P\.?O)",
    re.IGNORECASE,
)
BUYER_NAME_PATTERN = re.compile(
    r"(?:Buyer|Customer|Bill\s*To|Sold\s*To|Ship\s*To|Client|العميل)[\s:]+([A-Z][A-Za-z\s&.,]{3,60}?)(?:\n|TRN|Address|P\.?O)",
    re.IGNORECASE,
)

# Currency detection
CURRENCY_PATTERN = re.compile(r"\b(AED|USD|EUR|GBP|SAR|QAR|BHD|OMR|KWD|INR)\b")


def _clean_amount(val: str) -> str:
    """Remove commas, whitespace from amount string."""
    return val.replace(",", "").strip()


def _tesseract_extract(file_bytes: bytes, filename: str, config: OCRConfig) -> InvoiceExtraction:
    """Extract invoice data using Tesseract OCR + regex."""
    import time
    start = time.time()

    extraction = InvoiceExtraction(provider="tesseract")
    extraction.document_hash = hashlib.sha256(file_bytes).hexdigest()[:16]

    # Write file to temp, run tesseract
    ext = os.path.splitext(filename)[1].lower() if filename else ".pdf"
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        if ext == ".pdf":
            # Convert PDF pages to images first, then OCR
            text = _tesseract_pdf(tmp_path, config.tesseract_lang)
        else:
            # Direct image OCR
            result = subprocess.run(
                ["tesseract", tmp_path, "stdout", "-l", config.tesseract_lang],
                capture_output=True, text=True, timeout=30,
            )
            text = result.stdout
    except FileNotFoundError:
        text = ""  # Tesseract not installed
    except subprocess.TimeoutExpired:
        text = ""
    finally:
        os.unlink(tmp_path)

    extraction.raw_text = text

    # Extract fields via regex
    _extract_fields_from_text(text, extraction)

    elapsed = (time.time() - start) * 1000
    extraction.processing_ms = int(elapsed)
    return extraction


def _tesseract_pdf(pdf_path: str, lang: str) -> str:
    """Convert PDF to images, then OCR each page."""
    text_parts = []
    try:
        # Use pdftoppm (poppler) to convert pages to images
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(
                ["pdftoppm", "-png", "-r", "300", pdf_path, f"{tmpdir}/page"],
                capture_output=True, timeout=60,
            )
            page_files = sorted(
                f for f in os.listdir(tmpdir) if f.endswith(".png")
            )
            for pf in page_files:
                result = subprocess.run(
                    ["tesseract", f"{tmpdir}/{pf}", "stdout", "-l", lang],
                    capture_output=True, text=True, timeout=30,
                )
                text_parts.append(result.stdout)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return "\n".join(text_parts)


def _extract_fields_from_text(text: str, extraction: InvoiceExtraction):
    """Regex-based field extraction from OCR text — multi-tier with fallbacks."""
    if not text:
        return

    # ── Invoice number (3-tier: labeled > structured > fallback) ──
    inv_match = INV_LABELED.search(text)
    inv_conf = 0.85
    if not inv_match:
        inv_match = INV_STRUCTURED.search(text)
        inv_conf = 0.75
    if not inv_match:
        inv_match = INV_FALLBACK.search(text)
        inv_conf = 0.55
    if inv_match:
        num = inv_match.group(1).strip().rstrip(".,;:")
        # Guard against extracting garbage (must have at least one digit)
        if re.search(r"\d", num) and len(num) >= 3:
            extraction.invoice_number = num
            extraction.fields.append(ExtractedField("invoice_number", num, inv_conf))

    # ── Dates ──
    dates = DATE_PATTERN.findall(text)
    if dates:
        extraction.issue_date = dates[0]
        extraction.fields.append(ExtractedField("issue_date", dates[0], 0.7))
        if len(dates) > 1:
            extraction.due_date = dates[1]

    # ── TRN numbers (contextual first, then positional) ──
    labeled_trns = TRN_LABELED.findall(text)
    raw_trns = TRN_PATTERN.findall(text)
    # Clean labeled TRNs (remove dashes/spaces)
    all_trns = []
    for t in labeled_trns:
        cleaned = re.sub(r"[\s\-]", "", t)
        if len(cleaned) == 15 and cleaned.isdigit():
            all_trns.append(cleaned)
    for t in raw_trns:
        if t not in all_trns:
            all_trns.append(t)

    if all_trns:
        extraction.seller_trn = all_trns[0]
        extraction.fields.append(ExtractedField("seller_trn", all_trns[0], 0.85))
        if len(all_trns) > 1:
            extraction.buyer_trn = all_trns[1]
            extraction.fields.append(ExtractedField("buyer_trn", all_trns[1], 0.80))

    # ── Names (labeled extraction) ──
    seller_match = SELLER_NAME_PATTERN.search(text)
    if seller_match:
        name = seller_match.group(1).strip().rstrip(".,;:")
        if len(name) >= 3:
            extraction.seller_name = name
            extraction.fields.append(ExtractedField("seller_name", name, 0.70))

    buyer_match = BUYER_NAME_PATTERN.search(text)
    if buyer_match:
        name = buyer_match.group(1).strip().rstrip(".,;:")
        if len(name) >= 3:
            extraction.buyer_name = name
            extraction.fields.append(ExtractedField("buyer_name", name, 0.70))

    # ── Currency ──
    cur_match = CURRENCY_PATTERN.search(text)
    if cur_match:
        extraction.currency_code = cur_match.group(1).upper()

    # ── Amounts (specific labels first, then generic) ──
    total_match = TOTAL_PATTERN.search(text)
    if total_match:
        extraction.total_amount = _clean_amount(total_match.group(1))
        extraction.fields.append(ExtractedField("total_amount", extraction.total_amount, 0.80))

    vat_match = VAT_PATTERN.search(text)
    if vat_match:
        extraction.total_vat = _clean_amount(vat_match.group(1))
        extraction.fields.append(ExtractedField("total_vat", extraction.total_vat, 0.80))

    sub_match = SUBTOTAL_PATTERN.search(text)
    if sub_match:
        extraction.subtotal = _clean_amount(sub_match.group(1))
        extraction.fields.append(ExtractedField("subtotal", extraction.subtotal, 0.80))

    # If we have total and VAT but no subtotal, derive it
    if extraction.total_amount != "0" and extraction.total_vat != "0" and extraction.subtotal == "0":
        try:
            sub = Decimal(extraction.total_amount) - Decimal(extraction.total_vat)
            if sub > 0:
                extraction.subtotal = str(sub.quantize(Decimal("0.01")))
                extraction.fields.append(ExtractedField("subtotal", extraction.subtotal, 0.65))
        except (InvalidOperation, ValueError):
            pass

    # If we have subtotal but no total, try generic amounts as fallback
    if extraction.total_amount == "0":
        generic = AMOUNT_GENERIC.findall(text)
        amounts = sorted([Decimal(_clean_amount(a)) for a in generic if _clean_amount(a)], reverse=True)
        if amounts:
            extraction.total_amount = str(amounts[0])
            extraction.fields.append(ExtractedField("total_amount", extraction.total_amount, 0.50))

    # ── Confidence ──
    if extraction.fields:
        extraction.overall_confidence = round(
            sum(f.confidence for f in extraction.fields) / len(extraction.fields), 2
        )


# ═══════════════════════════════════════════════════════════
# AZURE DOCUMENT INTELLIGENCE PROVIDER
# ═══════════════════════════════════════════════════════════

def _azure_extract(file_bytes: bytes, filename: str, config: OCRConfig) -> InvoiceExtraction:
    """Extract invoice data using Azure Document Intelligence."""
    import time
    import httpx

    start = time.time()
    extraction = InvoiceExtraction(provider="azure")
    extraction.document_hash = hashlib.sha256(file_bytes).hexdigest()[:16]

    content_type = "application/pdf" if filename.lower().endswith(".pdf") else "image/jpeg"

    # Start analysis
    try:
        with httpx.Client(timeout=60) as client:
            resp = client.post(
                f"{config.azure_endpoint}/formrecognizer/documentModels/{config.azure_model}:analyze?api-version=2023-07-31",
                headers={
                    "Ocp-Apim-Subscription-Key": config.azure_key,
                    "Content-Type": content_type,
                },
                content=file_bytes,
            )

            if resp.status_code == 202:
                # Poll for result
                result_url = resp.headers.get("Operation-Location", "")
                import time as time_mod
                for _ in range(30):
                    time_mod.sleep(1)
                    poll = client.get(
                        result_url,
                        headers={"Ocp-Apim-Subscription-Key": config.azure_key},
                    )
                    data = poll.json()
                    if data.get("status") == "succeeded":
                        _parse_azure_result(data, extraction)
                        break
                    elif data.get("status") == "failed":
                        break
    except Exception:
        pass  # Fall through with empty extraction

    extraction.processing_ms = int((time.time() - start) * 1000)
    return extraction


def _parse_azure_result(data: dict, extraction: InvoiceExtraction):
    """Parse Azure DI result into InvoiceExtraction."""
    result = data.get("analyzeResult", {})
    documents = result.get("documents", [])
    if not documents:
        return

    doc = documents[0]
    fields = doc.get("fields", {})

    def _get(name, default=""):
        f = fields.get(name, {})
        val = f.get("valueString") or f.get("content", default)
        conf = f.get("confidence", 0)
        if val and val != default:
            extraction.fields.append(ExtractedField(name, str(val), conf))
        return str(val) if val else default

    extraction.invoice_number = _get("InvoiceId")
    extraction.issue_date = _get("InvoiceDate")
    extraction.due_date = _get("DueDate")
    extraction.seller_name = _get("VendorName")
    extraction.seller_trn = _get("VendorTaxId")
    extraction.buyer_name = _get("CustomerName")
    extraction.buyer_trn = _get("CustomerTaxId")

    # Amounts
    for amount_field, attr in [
        ("SubTotal", "subtotal"),
        ("TotalTax", "total_vat"),
        ("InvoiceTotal", "total_amount"),
    ]:
        f = fields.get(amount_field, {})
        val = f.get("valueCurrency", {}).get("amount") or f.get("valueNumber")
        if val is not None:
            setattr(extraction, attr, str(val))
            extraction.fields.append(ExtractedField(amount_field, str(val), f.get("confidence", 0)))

    # Currency
    cur_field = fields.get("InvoiceTotal", {}).get("valueCurrency", {})
    if cur_field.get("currencyCode"):
        extraction.currency_code = cur_field["currencyCode"]

    # Line items
    items_field = fields.get("Items", {})
    for item in items_field.get("valueArray", []):
        item_fields = item.get("valueObject", {})
        extraction.line_items.append({
            "description": item_fields.get("Description", {}).get("content", ""),
            "quantity": str(item_fields.get("Quantity", {}).get("valueNumber", 1)),
            "unit_price": str(item_fields.get("UnitPrice", {}).get("valueCurrency", {}).get("amount", 0)),
            "amount": str(item_fields.get("Amount", {}).get("valueCurrency", {}).get("amount", 0)),
        })

    # Overall confidence
    if extraction.fields:
        extraction.overall_confidence = round(
            sum(f.confidence for f in extraction.fields) / len(extraction.fields), 2
        )


# ═══════════════════════════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════════════════════════

def extract_invoice(
    file_bytes: bytes,
    filename: str = "document.pdf",
    config: Optional[OCRConfig] = None,
) -> InvoiceExtraction:
    """
    Extract structured invoice data from a document.

    Args:
        file_bytes: Raw file content (PDF or image)
        filename: Original filename (for type detection)
        config: OCR configuration (defaults to env-based)

    Returns:
        InvoiceExtraction with extracted fields and confidence scores
    """
    if config is None:
        config = OCRConfig.from_env()

    if config.provider == OCRProvider.AZURE and config.azure_endpoint and config.azure_key:
        return _azure_extract(file_bytes, filename, config)
    elif config.provider == OCRProvider.TESSERACT:
        return _tesseract_extract(file_bytes, filename, config)
    elif config.provider == OCRProvider.AUTO:
        # Try Azure first, fallback to Tesseract
        if config.azure_endpoint and config.azure_key:
            result = _azure_extract(file_bytes, filename, config)
            if result.overall_confidence >= config.confidence_threshold:
                return result
        return _tesseract_extract(file_bytes, filename, config)
    else:
        return _tesseract_extract(file_bytes, filename, config)


def extract_invoice_from_text(text: str) -> InvoiceExtraction:
    """
    Extract invoice data from already-OCR'd text.
    Useful for testing or when text is available directly.
    """
    extraction = InvoiceExtraction(provider="text", raw_text=text)
    _extract_fields_from_text(text, extraction)
    return extraction
