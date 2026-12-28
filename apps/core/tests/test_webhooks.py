import json

import pytest

from fake_stripe import WEBHOOK_SECRET, sign
from fbx_platform.config import get_settings
from fbx_platform.models import BusinessMembership

URL = "/v1/webhooks/stripe"
MEMBER = {"X-Test-Uid": "partner", "X-Test-Email": "partner@example.com"}


def _partner_paid(event_id="evt_partner"):
    return {
        "id": event_id,
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "metadata": {"fbx_checkout_kind": "platform_partner", "fbx_user_id": "partner"},
                "subscription": "sub_partner",
            }
        },
    }


def _role(client):
    return client.get("/v1/users/me", headers=MEMBER).json()["role"]


@pytest.mark.parametrize("secret", [None, "", WEBHOOK_SECRET])
@pytest.mark.parametrize("signed_with", [None, "", "whsec_other"])
def test_an_unsigned_or_badly_signed_event_is_refused(client, monkeypatch, secret, signed_with):
    monkeypatch.setattr(get_settings(), "stripe_webhook_secret", secret)
    assert _role(client) == "common"
    if signed_with is None:
        payload, headers = json.dumps(_partner_paid()), {}
    else:
        payload, headers = sign(_partner_paid(), signed_with)
    assert client.post(URL, content=payload, headers=headers).status_code == 400
    assert _role(client) == "common"


def test_a_repeated_event_is_ignored(client, post_webhook, db_session):
    client.get("/v1/users/me", headers=MEMBER)
    event = {
        "id": "evt_plan",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "metadata": {
                    "fbx_checkout_kind": "business_plan",
                    "fbx_user_id": "partner",
                    "fbx_plan_id": "00000000-0000-0000-0000-000000000001",
                    "fbx_business_id": "00000000-0000-0000-0000-000000000002",
                }
            }
        },
    }
    assert [post_webhook(event).status_code for _ in range(2)] == [200, 200]
    assert db_session.query(BusinessMembership).count() == 1


def test_a_failed_event_runs_again_when_stripe_retries(client, post_webhook, monkeypatch):
    client.get("/v1/users/me", headers=MEMBER)
    with monkeypatch.context() as patch:
        patch.setattr(
            "apps.fbx_api.routers.webhooks.apply_checkout_session_completed", lambda *_: 1 / 0
        )
        with pytest.raises(ZeroDivisionError):
            post_webhook(_partner_paid())
    assert _role(client) == "common"
    assert post_webhook(_partner_paid()).status_code == 200
    assert _role(client) == "partner"
