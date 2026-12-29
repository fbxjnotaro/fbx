"""The deploy script refuses a server whose Stripe webhooks could not work or could be forged."""

import subprocess
from pathlib import Path

import pytest

LIBRARY = Path(__file__).resolve().parents[3] / "deploy" / "lib" / "fbx-deploy.sh"
MAIL = "RESEND_API_KEY=re_x\nEMAIL_FROM=fbx <noreply@example.com>\n"


def _check(tmp_path, env):
    env_file = tmp_path / "apps" / "core" / ".env"
    env_file.parent.mkdir(parents=True)
    env_file.write_text(env)
    return subprocess.run(
        ["bash", "-c", 'source "$1"; fbx_check_secrets "$2"', "bash", str(LIBRARY), str(tmp_path)],
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    "stripe",
    [
        "",
        "STRIPE_SECRET_KEY=\nSTRIPE_WEBHOOK_SECRET=\n",
        "STRIPE_SECRET_KEY=sk_test_x\nSTRIPE_WEBHOOK_SECRET=whsec_x\n",
        'STRIPE_SECRET_KEY=sk_test_x\nSTRIPE_WEBHOOK_SECRET=\nSTRIPE_WEBHOOK_SECRET="whsec_x"\n',
    ],
)
def test_accepted(tmp_path, stripe):
    result = _check(tmp_path, MAIL + stripe)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "stripe",
    [
        "STRIPE_SECRET_KEY=sk_test_x\n",
        "STRIPE_SECRET_KEY=sk_test_x\nSTRIPE_WEBHOOK_SECRET=\n",
        'STRIPE_SECRET_KEY=sk_test_x\nSTRIPE_WEBHOOK_SECRET=""\n',
        "STRIPE_SECRET_KEY=sk_test_x\n# STRIPE_WEBHOOK_SECRET=whsec_x\n",
        "STRIPE_SECRET_KEY=sk_test_x\nSTRIPE_WEBHOOK_SECRET=sk_test_hidden\n",
        "STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret\n",
    ],
)
def test_refused_without_printing_the_value(tmp_path, stripe):
    result = _check(tmp_path, MAIL + stripe)
    assert result.returncode != 0
    assert "STRIPE_WEBHOOK_SECRET" in result.stdout
    assert "hidden" not in result.stdout + result.stderr


def test_mail_settings_are_still_required(tmp_path):
    result = _check(tmp_path, "EMAIL_FROM=x\n")
    assert result.returncode != 0
    assert "RESEND_API_KEY" in result.stdout
