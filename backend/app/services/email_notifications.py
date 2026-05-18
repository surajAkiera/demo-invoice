"""
Aarama E-Invoicing — Email Notification Service (Session 14)
Sends transactional emails for invoice lifecycle events.

Providers:
  1. SendGrid (production — API key based)
  2. SMTP (fallback — standard SMTP relay)

Email Types:
  - exception_alert: Validation failure requiring attention
  - submission_confirmation: Invoice accepted by FTA
  - compliance_summary: Periodic compliance report
  - batch_complete: Bulk upload/validation completed
"""
import os
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
import logging

logger = logging.getLogger("aarama.email")


class EmailProvider(str, Enum):
    SENDGRID = "sendgrid"
    SMTP = "smtp"
    CONSOLE = "console"   # Dev: log to stdout


class EmailType(str, Enum):
    EXCEPTION_ALERT = "exception_alert"
    SUBMISSION_CONFIRMATION = "submission_confirmation"
    COMPLIANCE_SUMMARY = "compliance_summary"
    BATCH_COMPLETE = "batch_complete"


@dataclass
class EmailConfig:
    provider: EmailProvider = EmailProvider.CONSOLE
    sendgrid_api_key: str = ""
    sendgrid_from_email: str = "notifications@aarama.ae"
    sendgrid_from_name: str = "Aarama E-Invoicing"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    enabled: bool = True

    @classmethod
    def from_env(cls) -> "EmailConfig":
        provider_str = os.getenv("EMAIL_PROVIDER", "console").lower()
        provider = {
            "sendgrid": EmailProvider.SENDGRID,
            "smtp": EmailProvider.SMTP,
        }.get(provider_str, EmailProvider.CONSOLE)

        return cls(
            provider=provider,
            sendgrid_api_key=os.getenv("SENDGRID_API_KEY", ""),
            sendgrid_from_email=os.getenv("SENDGRID_FROM_EMAIL", "notifications@aarama.ae"),
            smtp_host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
            smtp_port=int(os.getenv("SMTP_PORT", "587")),
            smtp_user=os.getenv("SMTP_USER", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            smtp_from_email=os.getenv("SMTP_FROM_EMAIL", ""),
            enabled=os.getenv("EMAIL_ENABLED", "true").lower() == "true",
        )


@dataclass
class EmailMessage:
    to: list[str]
    subject: str
    html_body: str
    text_body: str = ""
    cc: list[str] = field(default_factory=list)
    reply_to: str = ""
    email_type: EmailType = EmailType.EXCEPTION_ALERT
    metadata: dict = field(default_factory=dict)


@dataclass
class EmailResult:
    success: bool
    provider: str
    message_id: str = ""
    error: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# ═══════════════════════════════════════════════════════════
# EMAIL TEMPLATES
# ═══════════════════════════════════════════════════════════

TEMPLATES = {
    EmailType.EXCEPTION_ALERT: {
        "subject": "⚠️ Aarama: {count} Invoice Validation Exception(s) Require Attention",
        "html": """
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
  <div style="background: #1a365d; color: white; padding: 20px; text-align: center;">
    <h1 style="margin: 0; font-size: 22px;">Aarama E-Invoicing</h1>
  </div>
  <div style="padding: 20px; border: 1px solid #e2e8f0;">
    <h2 style="color: #c53030;">Validation Exceptions Detected</h2>
    <p><strong>{count}</strong> invoice(s) failed validation and require attention:</p>
    <table style="width: 100%; border-collapse: collapse; margin: 16px 0;">
      <tr style="background: #f7fafc;">
        <th style="text-align: left; padding: 8px; border-bottom: 2px solid #e2e8f0;">Invoice</th>
        <th style="text-align: left; padding: 8px; border-bottom: 2px solid #e2e8f0;">Error</th>
      </tr>
      {rows}
    </table>
    <p style="margin-top: 16px;">
      <a href="{dashboard_url}" style="background: #2b6cb0; color: white; padding: 10px 24px; text-decoration: none; border-radius: 4px;">
        View in Dashboard
      </a>
    </p>
  </div>
  <div style="padding: 12px 20px; background: #f7fafc; font-size: 12px; color: #718096; text-align: center;">
    Aarama E-Invoicing Platform | UAE e-Invoicing Compliance
  </div>
</div>""",
    },
    EmailType.SUBMISSION_CONFIRMATION: {
        "subject": "✅ Aarama: Invoice {invoice_number} Accepted by FTA",
        "html": """
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
  <div style="background: #1a365d; color: white; padding: 20px; text-align: center;">
    <h1 style="margin: 0; font-size: 22px;">Aarama E-Invoicing</h1>
  </div>
  <div style="padding: 20px; border: 1px solid #e2e8f0;">
    <h2 style="color: #276749;">Invoice Accepted</h2>
    <p>Invoice <strong>{invoice_number}</strong> has been accepted by the Federal Tax Authority.</p>
    <table style="width: 100%; margin: 16px 0;">
      <tr><td style="padding: 4px 0; color: #718096;">Submission ID:</td><td><strong>{submission_id}</strong></td></tr>
      <tr><td style="padding: 4px 0; color: #718096;">Amount:</td><td><strong>AED {amount}</strong></td></tr>
      <tr><td style="padding: 4px 0; color: #718096;">Date:</td><td>{date}</td></tr>
      <tr><td style="padding: 4px 0; color: #718096;">Buyer:</td><td>{buyer_name}</td></tr>
    </table>
  </div>
  <div style="padding: 12px 20px; background: #f7fafc; font-size: 12px; color: #718096; text-align: center;">
    Aarama E-Invoicing Platform | UAE e-Invoicing Compliance
  </div>
</div>""",
    },
    EmailType.BATCH_COMPLETE: {
        "subject": "📊 Aarama: Bulk Processing Complete — {total} Invoices",
        "html": """
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
  <div style="background: #1a365d; color: white; padding: 20px; text-align: center;">
    <h1 style="margin: 0; font-size: 22px;">Aarama E-Invoicing</h1>
  </div>
  <div style="padding: 20px; border: 1px solid #e2e8f0;">
    <h2>Bulk Processing Complete</h2>
    <table style="width: 100%; margin: 16px 0;">
      <tr><td style="padding: 4px 0; color: #718096;">Total:</td><td><strong>{total}</strong></td></tr>
      <tr><td style="padding: 4px 0; color: #276749;">Passed:</td><td><strong>{passed}</strong></td></tr>
      <tr><td style="padding: 4px 0; color: #c53030;">Failed:</td><td><strong>{failed}</strong></td></tr>
      <tr><td style="padding: 4px 0; color: #718096;">Duration:</td><td>{duration}</td></tr>
    </table>
  </div>
  <div style="padding: 12px 20px; background: #f7fafc; font-size: 12px; color: #718096; text-align: center;">
    Aarama E-Invoicing Platform | UAE e-Invoicing Compliance
  </div>
</div>""",
    },
    EmailType.COMPLIANCE_SUMMARY: {
        "subject": "📋 Aarama: {period} Compliance Summary — {pass_rate}% Pass Rate",
        "html": """
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
  <div style="background: #1a365d; color: white; padding: 20px; text-align: center;">
    <h1 style="margin: 0; font-size: 22px;">Aarama E-Invoicing</h1>
  </div>
  <div style="padding: 20px; border: 1px solid #e2e8f0;">
    <h2>Compliance Summary — {period}</h2>
    <div style="background: {level_color}; color: white; padding: 10px; text-align: center; border-radius: 4px; margin: 12px 0;">
      <strong>{level_text}</strong>
    </div>
    <table style="width: 100%; margin: 16px 0;">
      <tr><td style="padding: 4px 0;">Pass Rate:</td><td><strong>{pass_rate}%</strong></td></tr>
      <tr><td style="padding: 4px 0;">Total Invoices:</td><td>{total}</td></tr>
      <tr><td style="padding: 4px 0;">Penalty Exposure:</td><td>AED {penalty}</td></tr>
    </table>
  </div>
  <div style="padding: 12px 20px; background: #f7fafc; font-size: 12px; color: #718096; text-align: center;">
    Aarama E-Invoicing Platform | UAE e-Invoicing Compliance
  </div>
</div>""",
    },
}


# ═══════════════════════════════════════════════════════════
# SEND FUNCTIONS
# ═══════════════════════════════════════════════════════════

def _send_sendgrid(msg: EmailMessage, config: EmailConfig) -> EmailResult:
    """Send via SendGrid API v3."""
    import httpx

    payload = {
        "personalizations": [{"to": [{"email": e} for e in msg.to]}],
        "from": {"email": config.sendgrid_from_email, "name": config.sendgrid_from_name},
        "subject": msg.subject,
        "content": [
            {"type": "text/plain", "value": msg.text_body or msg.subject},
            {"type": "text/html", "value": msg.html_body},
        ],
    }
    if msg.cc:
        payload["personalizations"][0]["cc"] = [{"email": e} for e in msg.cc]
    if msg.reply_to:
        payload["reply_to"] = {"email": msg.reply_to}

    try:
        with httpx.Client(timeout=15) as client:
            resp = client.post(
                "https://api.sendgrid.com/v3/mail/send",
                json=payload,
                headers={
                    "Authorization": f"Bearer {config.sendgrid_api_key}",
                    "Content-Type": "application/json",
                },
            )
        if resp.status_code in (200, 201, 202):
            msg_id = resp.headers.get("X-Message-Id", "")
            return EmailResult(success=True, provider="sendgrid", message_id=msg_id)
        else:
            return EmailResult(success=False, provider="sendgrid", error=f"HTTP {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        return EmailResult(success=False, provider="sendgrid", error=str(e))


def _send_smtp(msg: EmailMessage, config: EmailConfig) -> EmailResult:
    """Send via SMTP relay."""
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    try:
        email = MIMEMultipart("alternative")
        email["Subject"] = msg.subject
        email["From"] = config.smtp_from_email or config.smtp_user
        email["To"] = ", ".join(msg.to)

        email.attach(MIMEText(msg.text_body or msg.subject, "plain"))
        email.attach(MIMEText(msg.html_body, "html"))

        with smtplib.SMTP(config.smtp_host, config.smtp_port) as server:
            server.starttls()
            if config.smtp_user:
                server.login(config.smtp_user, config.smtp_password)
            server.send_message(email)

        return EmailResult(success=True, provider="smtp")
    except Exception as e:
        return EmailResult(success=False, provider="smtp", error=str(e))


def _send_console(msg: EmailMessage, config: EmailConfig) -> EmailResult:
    """Dev mode: log email to console."""
    logger.info(f"[EMAIL] To: {msg.to} | Subject: {msg.subject}")
    return EmailResult(success=True, provider="console", message_id="console-dev")


def send_email(msg: EmailMessage, config: Optional[EmailConfig] = None) -> EmailResult:
    """Send an email message using the configured provider."""
    if config is None:
        config = EmailConfig.from_env()

    if not config.enabled:
        return EmailResult(success=True, provider="disabled", message_id="disabled")

    dispatch = {
        EmailProvider.SENDGRID: _send_sendgrid,
        EmailProvider.SMTP: _send_smtp,
        EmailProvider.CONSOLE: _send_console,
    }
    sender = dispatch.get(config.provider, _send_console)
    return sender(msg, config)


# ═══════════════════════════════════════════════════════════
# CONVENIENCE: BUILD + SEND TYPED EMAILS
# ═══════════════════════════════════════════════════════════

def _try_rich_template(email_type: str, context: dict, dashboard_url: str = "https://app.aarama.ae"):
    """Try to render using rich HTML templates, fall back to inline templates."""
    try:
        from app.services.email_templates import render_email
        return render_email(email_type, context, dashboard_url=dashboard_url)
    except Exception:
        return None


def send_exception_alert(
    to: list[str],
    exceptions: list[dict],
    dashboard_url: str = "https://app.aarama.ae/exceptions",
    config: Optional[EmailConfig] = None,
) -> EmailResult:
    """Send validation exception alert."""
    # Try rich template first
    rich = _try_rich_template("exception_alert", {
        "count": len(exceptions),
        "high_priority": sum(1 for e in exceptions if e.get("priority", "").upper() == "HIGH"),
        "ai_resolvable": 0,
    }, dashboard_url)

    if rich:
        # Build rows for rich template
        try:
            from app.services.email_templates import build_exception_alert
            rich = build_exception_alert(exceptions, dashboard_url)
        except Exception:
            rich = None

    if rich:
        msg = EmailMessage(
            to=to, subject=rich["subject"],
            html_body=rich["html"], text_body=rich.get("text", ""),
            email_type=EmailType.EXCEPTION_ALERT,
        )
    else:
        # Fallback to inline templates
        tmpl = TEMPLATES[EmailType.EXCEPTION_ALERT]
        rows = ""
        for exc in exceptions[:10]:
            rows += f'<tr><td style="padding: 6px; border-bottom: 1px solid #e2e8f0;">{exc.get("invoice_number", "N/A")}</td>'
            rows += f'<td style="padding: 6px; border-bottom: 1px solid #e2e8f0;">{exc.get("error", "Validation failed")}</td></tr>'
        msg = EmailMessage(
            to=to,
            subject=tmpl["subject"].format(count=len(exceptions)),
            html_body=tmpl["html"].format(count=len(exceptions), rows=rows, dashboard_url=dashboard_url),
            email_type=EmailType.EXCEPTION_ALERT,
        )
    return send_email(msg, config)


def send_submission_confirmation(
    to: list[str],
    invoice_number: str,
    submission_id: str,
    amount: str,
    date_str: str,
    buyer_name: str = "",
    config: Optional[EmailConfig] = None,
) -> EmailResult:
    """Send FTA submission confirmation."""
    try:
        from app.services.email_templates import build_submission_confirmation
        rich = build_submission_confirmation({
            "invoice_number": invoice_number, "total_amount": amount,
            "buyer_name": buyer_name, "invoice_date": date_str,
        }, submission_id)
        msg = EmailMessage(
            to=to, subject=rich["subject"],
            html_body=rich["html"], text_body=rich.get("text", ""),
            email_type=EmailType.SUBMISSION_CONFIRMATION,
        )
    except Exception:
        tmpl = TEMPLATES[EmailType.SUBMISSION_CONFIRMATION]
        msg = EmailMessage(
            to=to,
            subject=tmpl["subject"].format(invoice_number=invoice_number),
            html_body=tmpl["html"].format(
                invoice_number=invoice_number, submission_id=submission_id,
                amount=amount, date=date_str, buyer_name=buyer_name,
            ),
            email_type=EmailType.SUBMISSION_CONFIRMATION,
        )
    return send_email(msg, config)


def send_batch_complete(
    to: list[str],
    total: int, passed: int, failed: int, duration: str,
    config: Optional[EmailConfig] = None,
) -> EmailResult:
    """Send bulk processing completion notification."""
    try:
        from app.services.email_templates import build_batch_complete
        rich = build_batch_complete(total, passed, failed, duration)
        msg = EmailMessage(
            to=to, subject=rich["subject"],
            html_body=rich["html"], text_body=rich.get("text", ""),
            email_type=EmailType.BATCH_COMPLETE,
        )
    except Exception:
        tmpl = TEMPLATES[EmailType.BATCH_COMPLETE]
        msg = EmailMessage(
            to=to,
            subject=tmpl["subject"].format(total=total),
            html_body=tmpl["html"].format(total=total, passed=passed, failed=failed, duration=duration),
            email_type=EmailType.BATCH_COMPLETE,
        )
    return send_email(msg, config)
