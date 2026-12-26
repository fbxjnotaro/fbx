"""Resend delivery vs console/outbox fallback."""

from __future__ import annotations

import base64
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from fbx_platform import mailer
from fbx_platform.config import get_settings

REPO_ROOT = Path(__file__).resolve().parents[3]


def web_color(name: str) -> str:
    css = (REPO_ROOT / "apps/web/src/app/globals.css").read_text()
    return re.search(rf"--fbx-{name}:\s*(#[0-9a-fA-F]+);", css)[1]


@pytest.fixture(autouse=True)
def _reset_mailer_and_settings():
    mailer.outbox.clear()
    for key in ("RESEND_API_KEY", "EMAIL_FROM", "EMAIL_REPLY_TO"):
        os.environ.pop(key, None)
    get_settings.cache_clear()
    yield
    mailer.outbox.clear()
    for key in ("RESEND_API_KEY", "EMAIL_FROM", "EMAIL_REPLY_TO"):
        os.environ.pop(key, None)
    get_settings.cache_clear()


def test_console_fallback_without_resend(capsys):
    mailer.send_email("a@example.com", "Hello", "Body text")
    assert len(mailer.outbox) == 1
    assert mailer.outbox[0].to == "a@example.com"
    captured = capsys.readouterr()
    assert "[mail] to=a@example.com" in captured.out
    assert "Body text" in captured.out


def test_resend_http_when_configured():
    os.environ["RESEND_API_KEY"] = "re_test_key"
    os.environ["EMAIL_FROM"] = "Functional Box <noreply@example.com>"
    os.environ["EMAIL_REPLY_TO"] = "support@example.com"
    get_settings.cache_clear()

    response = MagicMock()
    response.status = 200
    response.getcode.return_value = 200
    response.__enter__.return_value = response
    response.__exit__.return_value = False

    url = "https://fbx.example/verify-email#token=abc"
    body = f"Confirm: {url}"
    with patch("urllib.request.urlopen", return_value=response) as urlopen:
        mailer.send_email("user@example.com", "Confirm", body)

    assert len(mailer.outbox) == 1
    request = urlopen.call_args.args[0]
    assert request.full_url == mailer.RESEND_API_URL
    assert request.get_method() == "POST"
    assert request.headers["Authorization"] == "Bearer re_test_key"
    user_agent = request.get_header("User-agent")
    assert user_agent and not user_agent.startswith("Python-urllib")
    payload = json.loads(request.data.decode("utf-8"))
    assert {k: payload[k] for k in ("from", "to", "subject", "text", "reply_to")} == {
        "from": "Functional Box <noreply@example.com>",
        "to": ["user@example.com"],
        "subject": "Confirm",
        "text": body,
        "reply_to": "support@example.com",
    }

    html = payload["html"]
    assert f"background-color:{web_color('ink')}" in html
    assert f"color:{web_color('sand')}" in html
    assert f'<a href="{url}" style="color:{web_color("primary")};' in html

    [attachment] = payload["attachments"]
    logo = REPO_ROOT / "design/brand/lockup/png/email/email-header-600-on-ink.png"
    assert base64.b64decode(attachment["content"]) == logo.read_bytes()
    assert f'src="cid:{attachment["content_id"]}"' in html
    assert 'alt="Functional Box"' in html


def test_app_imports_under_the_dockerfile_pythonpath():
    core = REPO_ROOT / "apps/core"
    env = {**os.environ, "PYTHONPATH": f"{core}:{core / 'packages'}"}
    result = subprocess.run(
        [sys.executable, "-c", "import apps.fbx_api.main"],
        cwd=core,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_body_text_is_escaped_in_html():
    mailer.send_email("a@example.com", "Hello", "<b>x</b>")

    html = mailer.outbox[0].html
    assert "&lt;b&gt;x&lt;/b&gt;" in html
    assert "<b>" not in html


def test_resend_http_error_raises():
    os.environ["RESEND_API_KEY"] = "re_bad"
    os.environ["EMAIL_FROM"] = "noreply@example.com"
    get_settings.cache_clear()

    import urllib.error

    err = urllib.error.HTTPError(
        url=mailer.RESEND_API_URL,
        code=401,
        msg="Unauthorized",
        hdrs=None,
        fp=io.BytesIO(b'{"message":"invalid"}'),
    )
    with patch("urllib.request.urlopen", side_effect=err):
        with pytest.raises(RuntimeError, match="Resend send failed"):
            mailer.send_email("user@example.com", "x", "y")
    assert len(mailer.outbox) == 1
