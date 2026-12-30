import json
from datetime import datetime, timedelta, timezone

import pytest

from fake_stripe import FakeStripe, sign
from fbx_platform.config import get_settings
from fbx_platform.models import Business, User, UserRole, UserSession
from fbx_platform.security import hash_token

CONNECT_SECRET = "whsec_connect"
# Sessions whose second factor is fresh. X-Test-Uid cannot have one.
SELLER = {"Cookie": f"{get_settings().session_cookie_name}=seller"}
OTHER = {"Cookie": f"{get_settings().session_cookie_name}=other"}
START = {"title": "Lake Events", "entity_type": "individual"}
WEBHOOK = "/v1/webhooks/stripe/connect"


@pytest.fixture()
def fake(monkeypatch):
    fake = FakeStripe()
    monkeypatch.setattr("stripe._stripe_client.DEFAULT_API_BASE", fake.serve())
    for name, value in {
        "stripe_secret_key": "sk_test_fake",
        "stripe_publishable_key": "pk_test_fake",
        "stripe_connect_webhook_secret": CONNECT_SECRET,
    }.items():
        monkeypatch.setattr(get_settings(), name, value)
    yield fake
    fake.close()


@pytest.fixture(autouse=True)
def _signed_in_users(db_session):
    now = datetime.now(timezone.utc)
    for name in ("seller", "other"):
        db_session.add(User(id=name, email=f"{name}@example.com", email_verified_at=now))
        db_session.add(
            UserSession(
                token_hash=hash_token(name),
                user_id=name,
                last_seen_at=now,
                expires_at=now + timedelta(hours=1),
                second_factor_at=now,
            )
        )
    db_session.commit()


def _start(client, headers=SELLER, **changes):
    return client.post("/v1/sellers", json={**START, **changes}, headers=headers)


def _me(client, headers=SELLER):
    return client.get("/v1/sellers/me", headers=headers).json()


def _updated(fake, event_id="evt_1", account_id=None):
    account_id = account_id or next(iter(fake.accounts))
    return {
        "id": event_id,
        "object": "v2.core.event",
        "type": "v2.core.account[configuration.merchant].capability_status_updated",
        "related_object": {"id": account_id, "type": "v2.core.account"},
        "data": {},
    }


def _deliver(client, event):
    payload, headers = sign(event, CONNECT_SECRET)
    return client.post(WEBHOOK, content=payload, headers=headers)


def test_a_verified_user_starts_selling_without_a_partner_plan(client, fake):
    assert (_me(client)["business"], _me(client)["account"]) == (None, None)
    started = _start(client)
    assert started.status_code == 200, started.text
    assert started.json() == _me(client)
    assert started.json()["business"]["title"] == "Lake Events"
    assert started.json()["account"] == {
        "card_payments_status": "restricted",
        "transfers_status": "restricted",
        "requirements_status": "currently_due",
    }
    [account] = fake.accounts.values()
    assert account["payouts"] == {"schedule": {"interval": "manual"}}


def test_an_unverified_email_cannot_sell(client, fake, db_session):
    db_session.get(User, "seller").email_verified_at = None
    db_session.commit()
    refused = _start(client)
    assert (refused.status_code, refused.json()["detail"]) == (403, "email_not_verified")
    assert fake.requests == []


@pytest.mark.parametrize("age", [None, timedelta(minutes=31)])
def test_only_the_state_is_shown_without_a_fresh_second_factor(client, fake, db_session, age):
    business_id = _start(client).json()["business"]["id"]
    session = db_session.query(UserSession).filter_by(user_id="seller").one()
    session.second_factor_at = age and datetime.now(timezone.utc) - age
    db_session.commit()
    fake.requests.clear()
    for refused in (
        _start(client),
        client.post(f"/v1/sellers/{business_id}/account-session", headers=SELLER),
        _tax(client, business_id, TAX),
    ):
        assert (refused.status_code, refused.json()["detail"]) == (403, "second_factor_required")
    assert fake.requests == []
    assert _me(client)["account"]["card_payments_status"] == "restricted"


def test_a_test_header_opens_no_seller_account(client, fake):
    assert _start(client, headers={"X-Test-Uid": "seller"}).status_code == 401
    assert fake.requests == []


def test_starting_twice_keeps_one_business_and_one_account(client, fake, db_session):
    assert _start(client).json() == _start(client, title="Other name").json()
    assert len(fake.accounts) == 1
    assert db_session.query(Business).count() == 1


@pytest.mark.parametrize("failing_step", ["balance_settings", "commit"])
def test_a_retry_after_a_crash_reaches_the_same_account(client, fake, monkeypatch, failing_step):
    """The account exists at Stripe, but fbx did not get to save it."""
    if failing_step == "balance_settings":
        fake.refuse_path = "/v1/balance_settings"
        assert _start(client).status_code == 502
        fake.refuse_path = None
    else:
        with monkeypatch.context() as patch:
            patch.setattr("fbx_platform.connect_sellers._read_state", lambda *_: 1 / 0)
            with pytest.raises(ZeroDivisionError):
                _start(client)
    assert _me(client)["account"] is None

    assert _start(client, title="Changed", entity_type="company").status_code == 200
    [account] = fake.accounts.values()
    assert account["payouts"] == {"schedule": {"interval": "manual"}}
    created = [params for method, path, params in fake.requests if path == "/v2/core/accounts"]
    assert all(params == created[0] for params in created)


def test_only_the_owner_gets_a_session(client, fake, db_session):
    business_id = _start(client).json()["business"]["id"]
    url = f"/v1/sellers/{business_id}/account-session"
    session = client.post(url, headers=SELLER)
    assert session.json() == {"client_secret": f"{next(iter(fake.accounts))}_secret_x"}
    assert session.headers["Cache-Control"] == "no-store"

    assert client.post(url).status_code == 401
    assert client.post(url, headers=OTHER).status_code == 403
    db_session.get(User, "other").role = UserRole.admin
    db_session.commit()
    assert client.post(url, headers=OTHER).status_code == 403


def test_the_session_gives_no_control_over_money(client, fake):
    business_id = _start(client).json()["business"]["id"]
    client.post(f"/v1/sellers/{business_id}/account-session", headers=SELLER)
    components = fake.requests[-1][2]["components"]
    for name, feature in [
        ("payouts", "standard_payouts"),
        ("payouts", "instant_payouts"),
        ("payouts", "edit_payout_schedule"),
        ("payments", "refund_management"),
        ("payments", "dispute_management"),
        ("payments", "capture_payments"),
    ]:
        assert components[name]["features"][feature] == "false"


@pytest.mark.parametrize("key", [None, "", "sk_live_fake", "rk_test_fake", "rk_live_fake"])
def test_anything_but_a_test_key_is_refused(client, fake, monkeypatch, key):
    business_id = _start(client).json()["business"]["id"]
    fake.requests.clear()
    monkeypatch.setattr(get_settings(), "stripe_secret_key", key)
    assert client.get("/v1/sellers/me", headers=SELLER).status_code == 503
    assert _start(client).status_code == 503
    session = client.post(f"/v1/sellers/{business_id}/account-session", headers=SELLER)
    assert session.status_code == 503
    assert _deliver(client, _updated(fake)).status_code == 503
    assert fake.requests == []


def test_a_webhook_stores_the_current_state_of_the_account(client, fake):
    _start(client)
    fake.verify(next(iter(fake.accounts)))
    assert _me(client)["account"]["card_payments_status"] == "restricted"
    assert _deliver(client, _updated(fake)).status_code == 200
    active = {
        "card_payments_status": "active",
        "transfers_status": "active",
        "requirements_status": None,
    }
    assert _me(client)["account"] == active

    late = _updated(fake, "evt_0")
    late["data"] = {"updated_capability": "card_payments", "status": "pending"}
    assert _deliver(client, late).status_code == 200
    assert _me(client)["account"] == active


def test_a_v1_event_is_accepted_but_reads_nothing(client, fake):
    """Stripe sends it before the v2 account has changed."""
    _start(client)
    fake.requests.clear()
    event = {"id": "evt_v1", "type": "account.updated", "account": next(iter(fake.accounts))}
    assert _deliver(client, event).status_code == 200
    assert fake.requests == []


def test_a_repeated_event_does_not_call_stripe_again(client, fake):
    _start(client)
    event = _updated(fake)
    _deliver(client, event)
    calls = len(fake.requests)
    assert _deliver(client, event).status_code == 200
    assert len(fake.requests) == calls


def test_a_failed_event_works_when_stripe_retries_it(client, fake):
    _start(client)
    [account_id] = fake.accounts
    fake.verify(account_id)
    fake.refuse_path = f"/v2/core/accounts/{account_id}"
    assert _deliver(client, _updated(fake)).status_code == 502
    fake.refuse_path = None
    assert _deliver(client, _updated(fake)).status_code == 200
    assert _me(client)["account"]["card_payments_status"] == "active"


def test_an_event_of_an_unknown_account_is_accepted(client, fake):
    event = _updated(fake, "evt_x", "acct_x")
    assert _deliver(client, event).status_code == 200


@pytest.mark.parametrize("signed_with", [None, "", "whsec_other"])
def test_an_unsigned_or_badly_signed_event_is_refused(client, fake, signed_with):
    _start(client)
    fake.verify(next(iter(fake.accounts)))
    if signed_with is None:
        payload, headers = json.dumps(_updated(fake)), {}
    else:
        payload, headers = sign(_updated(fake), signed_with)
    assert client.post(WEBHOOK, content=payload, headers=headers).status_code == 400
    assert _me(client)["account"]["card_payments_status"] == "restricted"


def test_without_the_connect_secret_nothing_is_accepted(client, fake, monkeypatch):
    _start(client)
    monkeypatch.setattr(get_settings(), "stripe_connect_webhook_secret", None)
    assert _deliver(client, _updated(fake)).status_code == 400


def test_a_business_with_a_seller_account_cannot_be_deleted(client, fake):
    business_id = _start(client).json()["business"]["id"]
    assert client.delete(f"/v1/businesses/{business_id}", headers=SELLER).status_code == 409


TAX = {
    "legal_name": "Lake Events GmbH",
    "street": "Seestrasse 1",
    "postal_code": "8001",
    "city": "Zürich",
    "uid": "CHE-123.456.788",
    "vat_rate_bps": 810,
}


def _tax(client, business_id, body, headers=SELLER):
    return client.put(f"/v1/sellers/{business_id}/tax-details", json=body, headers=headers)


def test_the_owner_saves_valid_tax_details(client, fake):
    business_id = _start(client).json()["business"]["id"]
    saved = _tax(client, business_id, TAX)
    assert saved.status_code == 200, saved.text
    assert saved.json()["business"]["tax"] == TAX
    assert _me(client)["business"]["tax"]["uid"] == "CHE-123.456.788"


def test_a_wrong_uid_digit_or_format_is_refused(client, fake):
    business_id = _start(client).json()["business"]["id"]
    assert _tax(client, business_id, {**TAX, "uid": "CHE-123.456.789"}).json()["detail"] == "invalid_uid"
    assert _tax(client, business_id, {**TAX, "uid": "CHE-12"}).json()["detail"] == "invalid_uid"


def test_an_incomplete_address_is_refused(client, fake):
    business_id = _start(client).json()["business"]["id"]
    refused = _tax(client, business_id, {**TAX, "city": None, "vat_rate_bps": None})
    assert (refused.status_code, refused.json()["detail"]) == (422, "address_incomplete")


def test_mwst_without_a_uid_is_refused(client, fake):
    business_id = _start(client).json()["business"]["id"]
    refused = _tax(client, business_id, {**TAX, "uid": None})
    assert (refused.status_code, refused.json()["detail"]) == (422, "tax_details_incomplete")


def test_only_the_owner_saves_tax_details(client, fake):
    business_id = _start(client).json()["business"]["id"]
    assert _tax(client, business_id, TAX, headers=OTHER).status_code == 403
    assert client.put(f"/v1/sellers/{business_id}/tax-details", json=TAX).status_code == 401


def test_clearing_tax_details_stores_nulls(client, fake):
    business_id = _start(client).json()["business"]["id"]
    assert _tax(client, business_id, TAX).status_code == 200
    cleared = _tax(
        client,
        business_id,
        {
            "legal_name": None,
            "street": None,
            "postal_code": None,
            "city": None,
            "uid": None,
            "vat_rate_bps": None,
        },
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["business"]["tax"] == {
        "legal_name": None,
        "street": None,
        "postal_code": None,
        "city": None,
        "uid": None,
        "vat_rate_bps": None,
    }
