"""
Aarama E-Invoicing — Email Template Renderer
═════════════════════════════════════════════
Loads HTML templates from app/templates/email/, composes with base layout,
and renders variables using simple {{var}} substitution.

Supports:
  - {{variable}} — simple substitution
  - {{#section}}...{{/section}} — conditional blocks (present if truthy)
  - HTML template files per email type
  - Base layout with header, accent bar, footer, CTA button
"""
import os
import re
from pathlib import Path
from typing import Optional

TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "email"


def _load_template(name: str) -> str:
    """Load an HTML template file."""
    path = TEMPLATE_DIR / f"{name}.html"
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _render_vars(html: str, ctx: dict) -> str:
    """Replace {{var}} placeholders with context values."""
    def replace(match):
        key = match.group(1).strip()
        val = ctx.get(key, "")
        return str(val) if val is not None else ""
    return re.sub(r"\{\{(\w+)\}\}", replace, html)


def _render_sections(html: str, ctx: dict) -> str:
    """Process {{#section}}...{{/section}} conditional blocks."""
    def replace(match):
        key = match.group(1).strip()
        content = match.group(2)
        # Show block if key is truthy in context
        if ctx.get(key):
            return content
        return ""
    return re.sub(r"\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}", replace, html, flags=re.DOTALL)


def render_email(email_type: str, context: dict,
                 dashboard_url: str = "https://app.aarama.ae",
                 unsubscribe_url: str = "https://app.aarama.ae/settings/notifications") -> dict:
    """
    Render a complete email from template.

    Args:
        email_type: One of "exception_alert", "submission_confirmation",
                    "batch_complete", "compliance_summary"
        context: Template variables dict
        dashboard_url: URL for the CTA button
        unsubscribe_url: Footer unsubscribe link

    Returns:
        dict with "subject", "html", "text" keys
    """
    base = _load_template("base")
    content_tmpl = _load_template(email_type)

    if not base or not content_tmpl:
        # Fallback: render content-only without base layout
        if content_tmpl:
            html = _render_sections(content_tmpl, context)
            html = _render_vars(html, context)
            return {
                "subject": context.get("subject", "Aarama Notification"),
                "html": html,
                "text": _html_to_text(html),
            }
        return {
            "subject": context.get("subject", "Aarama Notification"),
            "html": f"<p>{context.get('message', 'Notification from Aarama')}</p>",
            "text": context.get("message", "Notification from Aarama"),
        }

    # Extract metadata from content template comments
    badge = _extract_comment(content_tmpl, "badge") or email_type.replace("_", " ").title()
    preheader = _extract_comment(content_tmpl, "preheader") or ""

    # Render content block
    rendered_content = _render_sections(content_tmpl, context)
    rendered_content = _render_vars(rendered_content, context)

    # Determine CTA
    cta_map = {
        "exception_alert": ("View Exceptions", f"{dashboard_url}/exceptions"),
        "submission_confirmation": ("View Invoice", f"{dashboard_url}/invoices"),
        "batch_complete": ("View Results", f"{dashboard_url}/invoices"),
        "compliance_summary": ("View Dashboard", f"{dashboard_url}"),
    }
    cta_text, cta_url = cta_map.get(email_type, ("Open Dashboard", dashboard_url))

    # Compose into base layout
    full_ctx = {
        **context,
        "content": rendered_content,
        "badge": _render_vars(badge, context),
        "preheader": _render_vars(preheader, context),
        "cta_text": cta_text,
        "cta_url": cta_url,
        "unsubscribe_url": unsubscribe_url,
        "cta": True,
    }

    html = _render_sections(base, full_ctx)
    html = _render_vars(html, full_ctx)

    # Build subject
    subject = _build_subject(email_type, context)

    return {
        "subject": subject,
        "html": html,
        "text": _html_to_text(rendered_content),
    }


def _extract_comment(html: str, key: str) -> Optional[str]:
    """Extract <!-- key: value --> from template comments."""
    match = re.search(rf"<!--\s*{key}:\s*(.*?)\s*-->", html)
    return match.group(1).strip() if match else None


def _build_subject(email_type: str, ctx: dict) -> str:
    """Build email subject line from type and context."""
    subjects = {
        "exception_alert": "⚠️ Aarama: {count} Invoice Validation Exception(s)",
        "submission_confirmation": "✅ Aarama: Invoice {invoice_number} Accepted by FTA",
        "batch_complete": "📦 Aarama: Bulk Processing Complete — {total} Invoices",
        "compliance_summary": "📋 Aarama: {period} Compliance Summary — {pass_rate}% Pass Rate",
    }
    tmpl = subjects.get(email_type, "Aarama E-Invoicing Notification")
    try:
        return tmpl.format(**{k: v for k, v in ctx.items() if isinstance(v, (str, int, float))})
    except (KeyError, ValueError):
        return tmpl


def _html_to_text(html: str) -> str:
    """Simple HTML to plain text conversion for email text body."""
    text = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"</p>|</div>|</tr>|</h[1-6]>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ═══════════════════════════════════════════════════════════
# CONVENIENCE BUILDERS
# ═══════════════════════════════════════════════════════════

def build_exception_alert(exceptions: list[dict], dashboard_url: str = "https://app.aarama.ae") -> dict:
    """Build exception alert email from a list of exception dicts."""
    rows_html = ""
    high = 0
    ai_count = 0

    AI_RESOLVABLE = {
        "IBR-132-AE", "IBR-133-AE", "IBR-134-AE", "IBR-143-AE",
        "IBR-144-AE", "IBR-145-AE", "IBR-146-AE",
        "CALC-TOTAL-INCL", "CALC-TOTAL-EXCL", "CALC-LINE-NET",
    }

    for exc in exceptions[:10]:  # Max 10 in email
        rule = exc.get("rule_id", "—")
        is_ai = rule in AI_RESOLVABLE
        if is_ai:
            ai_count += 1
        if exc.get("priority", "").upper() == "HIGH":
            high += 1
        rows_html += f"""
        <tr style="border-bottom:1px solid #1E2A45;">
          <td style="padding:8px 12px;font-size:13px;color:#E8EDF5;">{exc.get('invoice_number', '—')}</td>
          <td style="padding:8px 12px;font-size:12px;font-family:'Courier New',monospace;color:#FF6B6B;">{rule}</td>
          <td style="padding:8px 12px;font-size:12px;color:#7A8BA8;">{exc.get('error_message', '—')[:80]}</td>
        </tr>"""

    return render_email("exception_alert", {
        "count": len(exceptions),
        "high_priority": high,
        "ai_resolvable": ai_count,
        "rows": rows_html,
    }, dashboard_url=dashboard_url)


def build_submission_confirmation(invoice: dict, submission_id: str = "",
                                   dashboard_url: str = "https://app.aarama.ae") -> dict:
    """Build submission confirmation email."""
    return render_email("submission_confirmation", {
        "invoice_number": invoice.get("invoice_number", "—"),
        "amount": f"{float(invoice.get('total_amount', 0)):,.2f}",
        "buyer_name": invoice.get("buyer_name", "—"),
        "date": invoice.get("invoice_date", "—"),
        "submission_id": submission_id or "PENDING",
        "rules_passed": invoice.get("rules_passed", 140),
        "rules_total": invoice.get("rules_total", 140),
    }, dashboard_url=dashboard_url)


def build_batch_complete(total: int, passed: int, failed: int,
                          duration: str = "—",
                          dashboard_url: str = "https://app.aarama.ae") -> dict:
    """Build batch complete email."""
    pass_rate = round(passed / total * 100, 1) if total > 0 else 0
    color = "#10b981" if pass_rate >= 90 else "#FF9F43" if pass_rate >= 70 else "#FF6B6B"
    return render_email("batch_complete", {
        "total": total, "passed": passed, "failed": failed,
        "duration": duration, "pass_rate": pass_rate,
        "pass_rate_color": color,
        "has_failures": failed > 0,
    }, dashboard_url=dashboard_url)


def build_compliance_summary(total: int, pass_rate: float, exceptions: int,
                              penalty: float, period: str = "Monthly",
                              vat_rows: str = "", rule_rows: str = "",
                              dashboard_url: str = "https://app.aarama.ae") -> dict:
    """Build compliance summary email."""
    if pass_rate >= 95:
        level = ("Excellent", "#10b981", "rgba(16,185,129,0.12)", "rgba(16,185,129,0.3)")
    elif pass_rate >= 80:
        level = ("Good", "#4A9EFF", "rgba(74,158,255,0.12)", "rgba(74,158,255,0.3)")
    elif pass_rate >= 60:
        level = ("Needs Improvement", "#FF9F43", "rgba(255,159,67,0.12)", "rgba(255,159,67,0.3)")
    else:
        level = ("Critical", "#FF6B6B", "rgba(255,107,107,0.12)", "rgba(255,107,107,0.3)")

    return render_email("compliance_summary", {
        "period": period, "total": total, "pass_rate": pass_rate,
        "exceptions": exceptions, "penalty": f"{penalty:,.0f}",
        "level_text": level[0], "level_color": level[1],
        "level_bg": level[2], "level_border": level[3],
        "has_vat_breakdown": bool(vat_rows),
        "vat_rows": vat_rows,
        "has_top_rules": bool(rule_rows),
        "rule_rows": rule_rows,
    }, dashboard_url=dashboard_url)
