"""
Aarama E-Invoicing — PDF Report Generator (Session 15)
Transforms compliance report dataclasses into professional FTA-ready PDFs.

Report Types:
  1. FTA Invoice Register    → register_to_pdf()
  2. VAT Return Summary      → vat_return_to_pdf()
  3. Compliance Scorecard    → scorecard_to_pdf()
  4. Exception Aging Report  → aging_to_pdf()

All generators accept a report dataclass + optional output path,
return raw PDF bytes (for streaming) or write to file.

Uses reportlab Platypus for layout: headers, tables, footer stamps.
"""
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from typing import Optional
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable,
)


# ═══════════════════════════════════════════════════════════
# THEME / COLOURS
# ═══════════════════════════════════════════════════════════

# Aarama brand palette
BRAND_PRIMARY = colors.HexColor("#1a365d")   # Deep navy
BRAND_ACCENT = colors.HexColor("#2b6cb0")    # Blue accent
BRAND_LIGHT = colors.HexColor("#ebf8ff")     # Light blue bg
BRAND_SUCCESS = colors.HexColor("#276749")   # Green
BRAND_WARNING = colors.HexColor("#975a16")   # Amber
BRAND_DANGER = colors.HexColor("#9b2c2c")    # Red
TABLE_HEADER_BG = colors.HexColor("#2d3748")
TABLE_HEADER_FG = colors.white
TABLE_ALT_ROW = colors.HexColor("#f7fafc")
TABLE_BORDER = colors.HexColor("#cbd5e0")

COMPLIANCE_COLORS = {
    "GREEN": BRAND_SUCCESS,
    "YELLOW": BRAND_WARNING,
    "RED": BRAND_DANGER,
}


# ═══════════════════════════════════════════════════════════
# STYLES
# ═══════════════════════════════════════════════════════════

def _get_styles():
    """Build custom paragraph styles for Aarama reports."""
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "AaramaTitle",
            parent=base["Title"],
            fontSize=18,
            textColor=BRAND_PRIMARY,
            spaceAfter=4 * mm,
            fontName="Helvetica-Bold",
        ),
        "subtitle": ParagraphStyle(
            "AaramaSubtitle",
            parent=base["Normal"],
            fontSize=11,
            textColor=BRAND_ACCENT,
            spaceAfter=2 * mm,
            fontName="Helvetica",
        ),
        "heading": ParagraphStyle(
            "AaramaHeading",
            parent=base["Heading2"],
            fontSize=13,
            textColor=BRAND_PRIMARY,
            spaceBefore=6 * mm,
            spaceAfter=3 * mm,
            fontName="Helvetica-Bold",
        ),
        "normal": ParagraphStyle(
            "AaramaNormal",
            parent=base["Normal"],
            fontSize=9,
            leading=12,
            fontName="Helvetica",
        ),
        "small": ParagraphStyle(
            "AaramaSmall",
            parent=base["Normal"],
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#718096"),
            fontName="Helvetica",
        ),
        "cell": ParagraphStyle(
            "AaramaCell",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            fontName="Helvetica",
        ),
        "cell_right": ParagraphStyle(
            "AaramaCellRight",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            fontName="Helvetica",
            alignment=TA_RIGHT,
        ),
        "cell_bold": ParagraphStyle(
            "AaramaCellBold",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            fontName="Helvetica-Bold",
        ),
        "cell_header": ParagraphStyle(
            "AaramaCellHeader",
            parent=base["Normal"],
            fontSize=8,
            leading=10,
            fontName="Helvetica-Bold",
            textColor=TABLE_HEADER_FG,
        ),
        "footer": ParagraphStyle(
            "AaramaFooter",
            parent=base["Normal"],
            fontSize=7,
            textColor=colors.HexColor("#a0aec0"),
            fontName="Helvetica",
            alignment=TA_CENTER,
        ),
        "kpi_value": ParagraphStyle(
            "AaramaKPI",
            parent=base["Normal"],
            fontSize=22,
            fontName="Helvetica-Bold",
            alignment=TA_CENTER,
            textColor=BRAND_PRIMARY,
        ),
        "kpi_label": ParagraphStyle(
            "AaramaKPILabel",
            parent=base["Normal"],
            fontSize=8,
            fontName="Helvetica",
            alignment=TA_CENTER,
            textColor=colors.HexColor("#718096"),
        ),
    }
    return styles


# ═══════════════════════════════════════════════════════════
# COMMON BUILDING BLOCKS
# ═══════════════════════════════════════════════════════════

def _header_block(styles, title: str, meta) -> list:
    """Reusable report header: title + metadata strip."""
    elements = []

    # Title
    elements.append(Paragraph(f"AARAMA — {title}", styles["title"]))

    # Metadata table (2 columns)
    meta_data = []
    if meta.tenant_name:
        meta_data.append(["Entity:", meta.tenant_name])
    if meta.tenant_trn:
        meta_data.append(["TRN:", meta.tenant_trn])
    if meta.period_start:
        period = f"{meta.period_start} to {meta.period_end or 'present'}"
        meta_data.append(["Period:", period])
    meta_data.append(["Generated:", meta.generated_at.strftime("%Y-%m-%d %H:%M UTC")])
    meta_data.append(["Currency:", meta.currency])

    if meta_data:
        meta_table = Table(
            [[Paragraph(r[0], styles["cell_bold"]), Paragraph(str(r[1]), styles["cell"])]
             for r in meta_data],
            colWidths=[22 * mm, 80 * mm],
        )
        meta_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
        ]))
        elements.append(meta_table)

    elements.append(Spacer(1, 3 * mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=TABLE_BORDER))
    elements.append(Spacer(1, 4 * mm))

    return elements


def _styled_table(headers: list[str], rows: list[list], col_widths=None) -> Table:
    """Create a consistently styled data table."""
    styles = _get_styles()

    # Header row with styled paragraphs
    header_row = [Paragraph(h, styles["cell_header"]) for h in headers]

    # Data rows
    data_rows = []
    for row in rows:
        styled_row = []
        for cell in row:
            styled_row.append(Paragraph(str(cell), styles["cell"]))
        data_rows.append(styled_row)

    table_data = [header_row] + data_rows
    table = Table(table_data, colWidths=col_widths, repeatRows=1)

    # Style
    style_cmds = [
        # Header
        ("BACKGROUND", (0, 0), (-1, 0), TABLE_HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), TABLE_HEADER_FG),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        # Body
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        # Grid
        ("GRID", (0, 0), (-1, -1), 0.3, TABLE_BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 1, BRAND_PRIMARY),
        # Padding
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        # Alignment
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]

    # Alternating row colors
    for i in range(1, len(table_data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), TABLE_ALT_ROW))

    table.setStyle(TableStyle(style_cmds))
    return table


def _footer_stamp(canvas, doc):
    """Draw footer on every page: page number + legal disclaimer."""
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(colors.HexColor("#a0aec0"))

    page_width = A4[0]

    # Left: branding
    canvas.drawString(20 * mm, 10 * mm, "Aarama E-Invoicing Platform | aarama.ae")

    # Center: page number
    canvas.drawCentredString(
        page_width / 2, 10 * mm,
        f"Page {doc.page}"
    )

    # Right: confidential stamp
    canvas.drawRightString(
        page_width - 20 * mm, 10 * mm,
        "CONFIDENTIAL — For FTA filing purposes only"
    )

    canvas.restoreState()


def _build_pdf(elements: list, output_path: Optional[str] = None) -> bytes:
    """Render elements to PDF, return bytes."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        title="Aarama Compliance Report",
        author="Aarama E-Invoicing Platform",
    )
    doc.build(elements, onFirstPage=_footer_stamp, onLaterPages=_footer_stamp)

    pdf_bytes = buf.getvalue()

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)

    return pdf_bytes


def _fmt_amount(val) -> str:
    """Format Decimal for display: 1,234.56"""
    if isinstance(val, Decimal):
        return f"{val:,.2f}"
    try:
        return f"{Decimal(str(val)):,.2f}"
    except Exception:
        return str(val)


# ═══════════════════════════════════════════════════════════
# 1. FTA INVOICE REGISTER PDF
# ═══════════════════════════════════════════════════════════

def register_to_pdf(register, output_path: Optional[str] = None) -> bytes:
    """
    Generate FTA Invoice Register as PDF.

    Args:
        register: FTAInvoiceRegister dataclass from compliance_reports
        output_path: Optional file path to write PDF to disk

    Returns:
        PDF content as bytes
    """
    styles = _get_styles()
    elements = []

    # Header
    elements.extend(_header_block(styles, "FTA Invoice Register", register.meta))
    elements.append(Paragraph(
        "Per Ministerial Decision No. 243 of 2024, Article 6 — "
        "E-Invoicing Record-Keeping Requirements",
        styles["small"],
    ))
    elements.append(Spacer(1, 4 * mm))

    # Summary strip
    summary_data = [
        ["Total Invoices", "Taxable Amount", "VAT Amount", "Total Amount"],
        [
            str(register.meta.total_records),
            _fmt_amount(register.total_taxable),
            _fmt_amount(register.total_vat),
            _fmt_amount(register.total_amount),
        ],
    ]
    summary_table = Table(summary_data, colWidths=[40 * mm] * 4)
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_LIGHT),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.3, TABLE_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 5 * mm))

    # Breakdown by type
    if register.count_by_type:
        elements.append(Paragraph("Document Type Breakdown", styles["heading"]))
        type_rows = [[k, str(v)] for k, v in register.count_by_type.items()]
        type_table = _styled_table(["Document Type", "Count"], type_rows,
                                   col_widths=[80 * mm, 30 * mm])
        elements.append(type_table)
        elements.append(Spacer(1, 4 * mm))

    # Validation status breakdown
    if register.count_by_status:
        elements.append(Paragraph("Validation Status", styles["heading"]))
        status_rows = [[k, str(v)] for k, v in register.count_by_status.items()]
        elements.append(_styled_table(
            ["Status", "Count"], status_rows,
            col_widths=[80 * mm, 30 * mm],
        ))
        elements.append(Spacer(1, 4 * mm))

    # Detail table
    elements.append(Paragraph("Invoice Detail", styles["heading"]))
    headers = [
        "Invoice No", "Date", "Type", "Buyer", "Buyer TRN",
        "Taxable", "VAT", "Total", "Cat", "Status",
    ]
    col_widths = [22*mm, 18*mm, 20*mm, 24*mm, 22*mm,
                  18*mm, 16*mm, 18*mm, 10*mm, 14*mm]

    rows = []
    for e in register.entries:
        rows.append([
            e.invoice_number,
            e.invoice_date,
            e.document_type[:15],
            e.buyer_name[:18],
            e.buyer_trn,
            _fmt_amount(e.taxable_amount),
            _fmt_amount(e.vat_amount),
            _fmt_amount(e.total_amount),
            e.vat_category,
            e.validation_status[:6],
        ])

    elements.append(_styled_table(headers, rows, col_widths=col_widths))

    # Totals row
    elements.append(Spacer(1, 3 * mm))
    elements.append(Paragraph(
        f"<b>TOTALS — Taxable:</b> {register.meta.currency} {_fmt_amount(register.total_taxable)}  "
        f"| <b>VAT:</b> {register.meta.currency} {_fmt_amount(register.total_vat)}  "
        f"| <b>Total:</b> {register.meta.currency} {_fmt_amount(register.total_amount)}",
        styles["normal"],
    ))

    return _build_pdf(elements, output_path)


# ═══════════════════════════════════════════════════════════
# 2. VAT RETURN SUMMARY PDF
# ═══════════════════════════════════════════════════════════

def vat_return_to_pdf(summary, output_path: Optional[str] = None) -> bytes:
    """
    Generate VAT Return Summary (Form 201) as PDF.

    Args:
        summary: VATReturnSummary dataclass from compliance_reports
        output_path: Optional file path to write PDF

    Returns:
        PDF content as bytes
    """
    styles = _get_styles()
    elements = []

    # Header
    elements.extend(_header_block(styles, "VAT Return Summary — Form 201", summary.meta))
    elements.append(Paragraph(
        "Per Federal Decree-Law No. 8 of 2017 on Value Added Tax — "
        "UAE VAT Return Form 201",
        styles["small"],
    ))
    elements.append(Spacer(1, 5 * mm))

    # VAT boxes table
    headers = ["Box", "Description", "Amount (AED)", "VAT (AED)", "Invoices"]
    col_widths = [14*mm, 70*mm, 30*mm, 30*mm, 18*mm]

    rows = []
    for box in summary.boxes:
        rows.append([
            box.box_number,
            box.description,
            _fmt_amount(box.amount),
            _fmt_amount(box.vat),
            str(box.invoice_count) if box.invoice_count else "",
        ])

    elements.append(_styled_table(headers, rows, col_widths=col_widths))
    elements.append(Spacer(1, 5 * mm))

    # Net VAT summary box
    elements.append(Paragraph("VAT Position", styles["heading"]))

    vat_summary = [
        ["Total Output VAT Due", _fmt_amount(summary.total_output_vat)],
        ["Total Input VAT Recoverable", _fmt_amount(summary.total_input_vat)],
    ]

    net_label = "Net VAT Payable" if summary.net_vat_due >= 0 else "Net VAT Reclaimable"
    net_color = BRAND_DANGER if summary.net_vat_due >= 0 else BRAND_SUCCESS
    vat_summary.append([net_label, _fmt_amount(abs(summary.net_vat_due))])

    vat_table = Table(
        [[Paragraph(r[0], styles["cell_bold"]),
          Paragraph(f"AED {r[1]}", styles["cell_right"])]
         for r in vat_summary],
        colWidths=[80 * mm, 50 * mm],
    )
    vat_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.3, TABLE_BORDER),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#fff5f5") if summary.net_vat_due >= 0 else colors.HexColor("#f0fff4")),
        ("LINEABOVE", (0, -1), (-1, -1), 1.5, net_color),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(vat_table)

    return _build_pdf(elements, output_path)


# ═══════════════════════════════════════════════════════════
# 3. COMPLIANCE SCORECARD PDF
# ═══════════════════════════════════════════════════════════

def scorecard_to_pdf(scorecard, output_path: Optional[str] = None) -> bytes:
    """
    Generate Compliance Scorecard as PDF.

    Args:
        scorecard: ComplianceScorecard dataclass from compliance_reports
        output_path: Optional file path to write PDF

    Returns:
        PDF content as bytes
    """
    styles = _get_styles()
    elements = []

    # Header
    elements.extend(_header_block(styles, "Compliance Scorecard", scorecard.meta))
    elements.append(Paragraph(
        "Penalty framework per Cabinet Decision No. 106 of 2024",
        styles["small"],
    ))
    elements.append(Spacer(1, 5 * mm))

    # Compliance level banner — full width, centred text
    level = scorecard.compliance_level or "GREEN"
    level_color = COMPLIANCE_COLORS.get(level, BRAND_SUCCESS)
    level_text = {
        "GREEN": "COMPLIANT",
        "YELLOW": "AT RISK",
        "RED": "NON-COMPLIANT",
    }.get(level, level)

    page_content_w = A4[0] - 30 * mm  # matches doc margins (15mm each side)
    banner_style = ParagraphStyle(
        "BannerText", parent=styles["cell_bold"],
        fontSize=12, textColor=colors.white, alignment=TA_CENTER,
    )
    banner = Table(
        [[Paragraph(f"Compliance Status: {level_text}", banner_style)]],
        colWidths=[page_content_w],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), level_color),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(banner)
    elements.append(Spacer(1, 6 * mm))

    # KPI cards — 4 equal-width cells, values above labels
    kpi_col_w = page_content_w / 4
    kpi_value_style = ParagraphStyle(
        "KPIVal", parent=styles["normal"],
        fontSize=18, fontName="Helvetica-Bold",
        alignment=TA_CENTER, textColor=BRAND_PRIMARY,
        spaceBefore=0, spaceAfter=0,
    )
    kpi_label_style = ParagraphStyle(
        "KPILbl", parent=styles["small"],
        fontSize=8, alignment=TA_CENTER,
        spaceBefore=0, spaceAfter=0,
    )

    penalty_str = f"AED {_fmt_amount(scorecard.estimated_penalty)}"
    kpi_data = [
        [
            Paragraph(f"{scorecard.pass_rate}%", kpi_value_style),
            Paragraph(str(scorecard.total_invoices), kpi_value_style),
            Paragraph(str(scorecard.submitted), kpi_value_style),
            Paragraph(penalty_str, kpi_value_style),
        ],
        [
            Paragraph("Pass Rate", kpi_label_style),
            Paragraph("Total Invoices", kpi_label_style),
            Paragraph("Submitted to FTA", kpi_label_style),
            Paragraph("Est. Penalty", kpi_label_style),
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[kpi_col_w] * 4)
    kpi_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOX", (0, 0), (-1, -1), 0.5, TABLE_BORDER),
        ("LINEBEFORE", (1, 0), (1, -1), 0.3, TABLE_BORDER),
        ("LINEBEFORE", (2, 0), (2, -1), 0.3, TABLE_BORDER),
        ("LINEBEFORE", (3, 0), (3, -1), 0.3, TABLE_BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.3, TABLE_BORDER),
        ("BACKGROUND", (0, 0), (-1, -1), BRAND_LIGHT),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
    ]))
    elements.append(kpi_table)
    elements.append(Spacer(1, 6 * mm))

    # Detailed metrics
    elements.append(Paragraph("Detailed Metrics", styles["heading"]))
    detail_rows = [
        ["Total Invoices Processed", str(scorecard.total_invoices)],
        ["Validated", str(scorecard.validated)],
        ["Passed Validation", str(scorecard.passed)],
        ["Failed Validation", str(scorecard.failed)],
        ["Pending Validation", str(scorecard.pending)],
        ["Submitted to FTA", str(scorecard.submitted)],
        ["Validation Pass Rate", f"{scorecard.pass_rate}%"],
        ["Submission Rate", f"{scorecard.submission_rate}%"],
    ]
    if scorecard.trend_direction:
        trend_symbol = {"improving": "Improving", "declining": "Declining", "stable": "Stable"}.get(
            scorecard.trend_direction, scorecard.trend_direction)
        detail_rows.append(["Trend (vs prior period)", trend_symbol])

    elements.append(_styled_table(
        ["Metric", "Value"], detail_rows,
        col_widths=[page_content_w * 0.65, page_content_w * 0.35],
    ))
    elements.append(Spacer(1, 4 * mm))

    # Penalty breakdown
    if scorecard.penalty_breakdown:
        elements.append(Paragraph("Penalty Exposure Breakdown", styles["heading"]))
        pen_rows = [[p["type"], f"AED {_fmt_amount(p['amount'])}"]
                    for p in scorecard.penalty_breakdown]
        pen_rows.append(["TOTAL", f"AED {_fmt_amount(scorecard.estimated_penalty)}"])
        elements.append(_styled_table(
            ["Penalty Type", "Amount"], pen_rows,
            col_widths=[page_content_w * 0.7, page_content_w * 0.3],
        ))
        elements.append(Spacer(1, 4 * mm))

    # Top failure rules
    if scorecard.top_failures:
        elements.append(Paragraph("Top Validation Failures", styles["heading"]))
        fail_rows = [[f["rule_id"], str(f["count"])] for f in scorecard.top_failures[:10]]
        elements.append(_styled_table(
            ["Rule ID", "Failure Count"], fail_rows,
            col_widths=[page_content_w * 0.7, page_content_w * 0.3],
        ))

    return _build_pdf(elements, output_path)


# ═══════════════════════════════════════════════════════════
# 4. EXCEPTION AGING REPORT PDF
# ═══════════════════════════════════════════════════════════

def aging_to_pdf(report, output_path: Optional[str] = None) -> bytes:
    """
    Generate Exception Aging Report as PDF.

    Args:
        report: ExceptionAgingReport dataclass from compliance_reports
        output_path: Optional file path to write PDF

    Returns:
        PDF content as bytes
    """
    styles = _get_styles()
    elements = []

    # Header
    elements.extend(_header_block(styles, "Exception Aging Report", report.meta))
    elements.append(Spacer(1, 4 * mm))

    # Summary KPIs — 4 equal-width cells
    page_content_w = A4[0] - 30 * mm
    kpi_col_w = page_content_w / 4
    kpi_value_style = ParagraphStyle(
        "AgingKPIVal", fontSize=20, fontName="Helvetica-Bold",
        alignment=TA_CENTER, textColor=BRAND_PRIMARY,
    )
    kpi_label_style = ParagraphStyle(
        "AgingKPILbl", fontSize=8, fontName="Helvetica",
        alignment=TA_CENTER, textColor=colors.HexColor("#718096"),
    )
    kpi_data = [
        [
            Paragraph(str(report.total_open), kpi_value_style),
            Paragraph(f"AED {_fmt_amount(report.total_amount)}", kpi_value_style),
            Paragraph(f"{report.avg_age_days}", kpi_value_style),
            Paragraph(str(report.oldest_exception_days), kpi_value_style),
        ],
        [
            Paragraph("Open Exceptions", kpi_label_style),
            Paragraph("Total Amount at Risk", kpi_label_style),
            Paragraph("Avg Age (days)", kpi_label_style),
            Paragraph("Oldest (days)", kpi_label_style),
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[kpi_col_w] * 4)
    kpi_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOX", (0, 0), (-1, -1), 0.5, TABLE_BORDER),
        ("LINEBEFORE", (1, 0), (1, -1), 0.3, TABLE_BORDER),
        ("LINEBEFORE", (2, 0), (2, -1), 0.3, TABLE_BORDER),
        ("LINEBEFORE", (3, 0), (3, -1), 0.3, TABLE_BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.3, TABLE_BORDER),
        ("BACKGROUND", (0, 0), (-1, -1), BRAND_LIGHT),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
    ]))
    elements.append(kpi_table)
    elements.append(Spacer(1, 6 * mm))

    # Aging buckets table
    elements.append(Paragraph("Aging Buckets", styles["heading"]))

    bucket_rows = []
    for b in report.buckets:
        pct = round(b.count / report.total_open * 100, 1) if report.total_open > 0 else 0
        bucket_rows.append([
            b.label,
            str(b.count),
            _fmt_amount(b.total_amount),
            f"{pct}%",
        ])

    # Total row
    bucket_rows.append([
        "TOTAL",
        str(report.total_open),
        _fmt_amount(report.total_amount),
        "100%",
    ])

    elements.append(_styled_table(
        ["Age Bucket", "Count", "Amount (AED)", "% of Total"],
        bucket_rows,
        col_widths=[page_content_w * 0.3, page_content_w * 0.15, page_content_w * 0.35, page_content_w * 0.2],
    ))

    return _build_pdf(elements, output_path)


# ═══════════════════════════════════════════════════════════
# CONVENIENCE: GENERATE ANY REPORT TYPE
# ═══════════════════════════════════════════════════════════

def generate_pdf(report, output_path: Optional[str] = None) -> bytes:
    """
    Auto-dispatch to the correct PDF generator based on report type.

    Accepts any of:
      - FTAInvoiceRegister → register_to_pdf
      - VATReturnSummary   → vat_return_to_pdf
      - ComplianceScorecard → scorecard_to_pdf
      - ExceptionAgingReport → aging_to_pdf

    Returns PDF bytes. Optionally writes to output_path.
    """
    type_name = type(report).__name__

    dispatch = {
        "FTAInvoiceRegister": register_to_pdf,
        "VATReturnSummary": vat_return_to_pdf,
        "ComplianceScorecard": scorecard_to_pdf,
        "ExceptionAgingReport": aging_to_pdf,
    }

    generator = dispatch.get(type_name)
    if not generator:
        raise ValueError(
            f"Unsupported report type: {type_name}. "
            f"Expected one of: {list(dispatch.keys())}"
        )

    return generator(report, output_path)
