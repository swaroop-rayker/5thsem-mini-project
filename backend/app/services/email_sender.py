"""Transactional email via Brevo (https://developers.brevo.com/reference/sendtransacemail).

Only used when BREVO_API_KEY and EMAIL_SENDER are set. Sending never raises: callers get
False on failure and decide what to tell the user.
"""

import html
import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger("email_sender")

BREVO_SEND_URL = "https://api.brevo.com/v3/smtp/email"
REQUEST_TIMEOUT_SECONDS = 10.0

# Tests inject an httpx.MockTransport here.
_transport: httpx.AsyncBaseTransport | None = None


async def send_email(to: str, subject: str, text_body: str, html_body: str) -> bool:
    """Sends one email. Returns True if Brevo accepted it."""
    settings = get_settings()
    if not settings.email_enabled:
        return False
    payload = {
        "sender": {"email": settings.EMAIL_SENDER, "name": settings.EMAIL_SENDER_NAME},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": text_body,
        "htmlContent": html_body,
    }
    headers = {"api-key": settings.BREVO_API_KEY, "accept": "application/json"}
    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS, transport=_transport
        ) as client:
            response = await client.post(BREVO_SEND_URL, json=payload, headers=headers)
        if response.status_code in (200, 201, 202):
            return True
        logger.warning("Brevo rejected email (%s): %s", response.status_code, response.text[:300])
    except Exception as exc:
        logger.warning("Brevo send failed: %s", exc)
    return False


def _link_email(heading: str, intro: str, button: str, url: str, outro: str) -> tuple[str, str]:
    safe_url = html.escape(url, quote=True)
    text_body = f"{heading}\n\n{intro}\n\n{url}\n\n{outro}\n"
    html_body = (
        f'<div style="font-family:Arial,sans-serif;max-width:520px;color:#1a1a1a">'
        f'<h2 style="font-size:18px">{html.escape(heading)}</h2>'
        f"<p>{html.escape(intro)}</p>"
        f'<p><a href="{safe_url}" style="display:inline-block;padding:10px 16px;'
        f'background:#0f6e6e;color:#fff;text-decoration:none;border-radius:4px">'
        f"{html.escape(button)}</a></p>"
        f'<p style="font-size:12px;color:#555">Or paste this link into your browser:<br>'
        f"{safe_url}</p>"
        f'<p style="font-size:12px;color:#555">{html.escape(outro)}</p></div>'
    )
    return text_body, html_body


async def send_verification_email(to: str, token: str) -> bool:
    settings = get_settings()
    url = f"{settings.PUBLIC_APP_URL.rstrip('/')}/?verify={token}"
    text_body, html_body = _link_email(
        "Confirm your email address",
        "Thanks for creating an account on Skin Fungal Infection Detection. "
        "Confirm that this mailbox is yours to activate it.",
        "Confirm email",
        url,
        f"The link expires in {settings.VERIFY_TOKEN_EXPIRE_HOURS} hours. "
        "If you didn't sign up, ignore this email.",
    )
    return await send_email(to, "Confirm your email address", text_body, html_body)


async def send_password_reset_email(to: str, token: str) -> bool:
    settings = get_settings()
    url = f"{settings.PUBLIC_APP_URL.rstrip('/')}/?reset={token}"
    text_body, html_body = _link_email(
        "Reset your password",
        "Someone (hopefully you) asked to reset the password for this account.",
        "Choose a new password",
        url,
        f"The link expires in {settings.RESET_TOKEN_EXPIRE_MINUTES} minutes and works once. "
        "If you didn't ask for this, ignore this email; your password stays the same.",
    )
    return await send_email(to, "Reset your password", text_body, html_body)
