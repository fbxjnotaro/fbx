"""Outgoing e-mail via Resend when configured; otherwise console + in-memory `outbox`."""

from __future__ import annotations

import base64
import html
import json
import logging
import re
import urllib.error
import urllib.request
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from fbx_platform.config import get_settings

logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"
# Cloudflare in front of Resend answers 403 (error 1010) to urllib's default Python-urllib agent.
RESEND_USER_AGENT = "fbx-core/0.1 (https://github.com/fbxjnotaro/fbx)"

FBX_INK = "#202a26"
FBX_SAND = "#f7f6f4"
FBX_PRIMARY = "#ff603e"

LOGO_CONTENT_ID = "fbx-logo"
LOGO_BASE64 = base64.b64encode(
    Path(__file__).with_name("email-header-600-on-ink.png").read_bytes()
).decode("ascii")

_URL = re.compile(r"https?://\S+")
_LINK = re.compile(r"https?://\S+")


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    body: str
    html: str


outbox: deque[Email] = deque(maxlen=100)


def render_html(subject: str, body: str, lang: str = "en") -> str:
    paragraphs = "".join(
        f'<p style="margin:0 0 16px;">{_linkify(part).replace("\n", "<br>")}</p>'
        for part in html.escape(body).split("\n\n")
    )
    return (
        f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="dark">'
        f"<title>{html.escape(subject)}</title></head>"
        f'<body style="margin:0;padding:0;background-color:{FBX_INK};">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'bgcolor="{FBX_INK}" style="background-color:{FBX_INK};"><tr><td align="center">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        'style="max-width:600px;">'
        f'<tr><td><img src="cid:{LOGO_CONTENT_ID}" width="600" alt="Functional Box" '
        'style="display:block;width:100%;max-width:600px;height:auto;border:0;"></td></tr>'
        f'<tr><td style="padding:0 32px 40px;color:{FBX_SAND};'
        f'font-family:Roboto,Arial,sans-serif;font-size:16px;line-height:24px;">{paragraphs}</td></tr>'
        "</table></td></tr></table></body></html>"
    )


def _linkify(text: str) -> str:
    link_style = f"color:{FBX_PRIMARY};word-break:break-all;"
    return _URL.sub(lambda m: f'<a href="{m[0]}" style="{link_style}">{m[0]}</a>', text)


def one_line(text: str) -> str:
    """Organizer text goes to other people's inboxes, so it carries no links."""
    line = " ".join(_LINK.sub("", text).split())
    return line if len(line) <= 200 else f"{line[:199]}…"


def web(page: str) -> str:
    return f"{get_settings().public_web_url.rstrip('/')}/{page}"


def send_email(to: str, subject: str, body: str, lang: str = "en") -> None:
    """Always record in `outbox` (tests/local). Deliver with Resend when key + from are set."""
    email = Email(to=to, subject=subject, body=body, html=render_html(subject, body, lang))
    outbox.append(email)
    settings = get_settings()
    if settings.resend_api_key and settings.email_from:
        _send_via_resend(email)
        return
    print(f"[mail] to={to} subject={subject!r}\n{body}", flush=True)


def _send_via_resend(email: Email) -> None:
    settings = get_settings()
    payload: dict[str, object] = {
        "from": settings.email_from,
        "to": [email.to],
        "subject": email.subject,
        "text": email.body,
        "html": email.html,
        "attachments": [
            {"filename": "fbx-logo.png", "content": LOGO_BASE64, "content_id": LOGO_CONTENT_ID}
        ],
    }
    if settings.email_reply_to:
        payload["reply_to"] = settings.email_reply_to

    request = urllib.request.Request(
        RESEND_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {settings.resend_api_key}",
            "Content-Type": "application/json",
            "User-Agent": RESEND_USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status = getattr(response, "status", None) or response.getcode()
            if status < 200 or status >= 300:
                raise RuntimeError(f"Resend returned HTTP {status}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        logger.error("Resend send failed: HTTP %s %s", exc.code, detail)
        raise RuntimeError(f"Resend send failed: HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        logger.error("Resend unreachable: %s", exc.reason)
        raise RuntimeError(f"Resend unreachable: {exc.reason}") from exc
