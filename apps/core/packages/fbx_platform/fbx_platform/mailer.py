"""Outgoing e-mail via Resend when configured; otherwise console + in-memory `outbox`."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from collections import deque
from dataclasses import dataclass

from fbx_platform.config import get_settings

logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"
# Cloudflare in front of Resend answers 403 (error 1010) to urllib's default Python-urllib agent.
RESEND_USER_AGENT = "fbx-core/0.1 (https://github.com/fbxjnotaro/fbx)"


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    body: str


outbox: deque[Email] = deque(maxlen=100)


def send_email(to: str, subject: str, body: str) -> None:
    """Always record in `outbox` (tests/local). Deliver with Resend when key + from are set."""
    outbox.append(Email(to=to, subject=subject, body=body))
    settings = get_settings()
    if settings.resend_api_key and settings.email_from:
        _send_via_resend(to=to, subject=subject, body=body)
        return
    print(f"[mail] to={to} subject={subject!r}\n{body}", flush=True)


def _send_via_resend(*, to: str, subject: str, body: str) -> None:
    settings = get_settings()
    payload: dict[str, object] = {
        "from": settings.email_from,
        "to": [to],
        "subject": subject,
        "text": body,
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
