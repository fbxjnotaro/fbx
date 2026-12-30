import json
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
import stripe

from fake_stripe import DECLINED_CARD, WEBHOOK_SECRET, FakeStripe, sign
from fbx_platform import cli, mailer
from fbx_platform.config import Settings, get_settings
from fbx_platform.models import Event, PlusSubscription, User, UserProfile, UserRole
from fbx_platform.plus import count_offers
from fbx_platform.plus_mail import send_new_offers

ORGANIZER = {"X-Test-Uid": "organizer", "X-Test-Email": "organizer@example.com"}
FREE = {"X-Test-Uid": "free-user", "X-Test-Email": "free@example.com"}
MEMBER = {"X-Test-Uid": "member", "X-Test-Email": "member@example.com"}
ADMIN = {"X-Test-Uid": "admin", "X-Test-Email": "admin@example.com"}
RAPPERSWIL = {"lat": 47.2267, "lng": 8.8184}
SEARCH = "/v1/events/search?lat=47.2267&lng=8.8184&radius=50"


@pytest.fixture(autouse=True)
def _plus_on(monkeypatch):
    monkeypatch.setattr(get_settings(), "plus_enabled", True)


@pytest.fixture(autouse=True)
def _clear_outbox():
    mailer.outbox.clear()


@pytest.fixture()
def fake_stripe(monkeypatch):
    fake = FakeStripe()
    monkeypatch.setattr(stripe, "api_base", fake.serve())
    for name, value in {
        "stripe_secret_key": "sk_test_fake",
        "stripe_publishable_key": "pk_test_fake",
        "stripe_webhook_secret": WEBHOOK_SECRET,
        "stripe_plus_month_price_id": "price_month",
        "stripe_plus_year_price_id": "price_year",
    }.items():
        monkeypatch.setattr(get_settings(), name, value)
    yield fake
    fake.close()


def _event(client, headers=ORGANIZER, days=3, **overrides):
    start = datetime.now(timezone.utc) + timedelta(days=days)
    body = {
        "title": "Lake run",
        "from_datetime": start.isoformat(),
        "to_datetime": (start + timedelta(hours=2)).isoformat(),
        "latitude": RAPPERSWIL["lat"],
        "longitude": RAPPERSWIL["lng"],
        "active": 1,
        "price_cents": 0,
        **overrides,
    }
    response = client.post("/v1/events", json=body, headers=headers)
    assert response.status_code == 201, response.json()
    return response.json()


def _offers(client, count):
    for number in range(count):
        _event(client, title=f"Offer {number}", free_drink=True)


def _import(client, db_session, dry_run=False, **overrides):
    _admin(client, db_session)
    start = datetime.now(timezone.utc) + timedelta(days=3)
    row = {
        "external_id": "imported-1",
        "title": "Neujahrslauf",
        "from_datetime": start.isoformat(),
        "to_datetime": (start + timedelta(hours=2)).isoformat(),
        "latitude": RAPPERSWIL["lat"],
        "longitude": RAPPERSWIL["lng"],
        "active": 1,
        **overrides,
    }
    return client.post(
        f"/v1/events/bulk?source=imported&dry_run={dry_run}", json={"events": [row]}, headers=ADMIN
    )


def _admin(client, db_session):
    client.get("/v1/users/me", headers=ADMIN)
    db_session.get(User, "admin").role = UserRole.admin
    db_session.commit()


def _deliver(client, fake, events=None):
    """Post the signed events and forget them."""
    pending = list(fake.events if events is None else events)
    if events is None:
        fake.events.clear()
    for event in pending:
        payload, headers = sign(event)
        response = client.post("/v1/webhooks/stripe", content=payload, headers=headers)
        assert response.status_code == 200, response.text
    return pending


def _checkout(client, interval="month", headers=MEMBER):
    return client.post("/v1/plus/checkout", json={"interval": interval}, headers=headers)


def _subscribe(client, fake, interval="month", headers=MEMBER):
    checkout = _checkout(client, interval, headers)
    assert checkout.status_code == 200, checkout.json()
    fake.confirm(checkout.json()["client_secret"])
    _deliver(client, fake)
    return next(reversed(fake.subscriptions))


def _me(client, headers=MEMBER):
    return client.get("/v1/plus/me", headers=headers).json()


def _grant_plus(client, db_session, headers=MEMBER):
    client.get("/v1/users/me", headers=headers)
    db_session.add(
        PlusSubscription(
            stripe_subscription_id=f"sub_{headers['X-Test-Uid']}",
            user_id=headers["X-Test-Uid"],
            interval="month",
            status="active",
            current_period_end=datetime.now(timezone.utc) + timedelta(days=20),
        )
    )
    db_session.commit()


# Who sees what


def test_switched_off_everyone_sees_the_offers_and_nobody_can_buy(client, fake_stripe, monkeypatch):
    monkeypatch.setattr(get_settings(), "plus_enabled", False)
    _offers(client, 8)
    event = _event(client, title="Tea", free_drink=True, free_offer="Free tea", tags="free drinks")

    for headers in ({}, FREE):
        found = client.get(f"{SEARCH}&tags=free_drink", headers=headers).json()
        assert found["total"] == 9
        tea = next(item for item in found["events"] if item["title"] == "Tea")
        assert tea["free_offer"] == "Free tea"
        assert {"free_drink", "free drinks"} <= set(tea["tags"])
    assert client.get(f"/v1/events/{event['id']}", headers=FREE).json()["free_drink"] is True

    saved = client.patch("/v1/users/me", json={"interests": ["free_food"]}, headers=FREE)
    assert saved.json()["profile"]["interests"] == ["free_food"]

    offers = client.get("/v1/plus/offers").json()
    assert (offers["enabled"], offers["publishable_key"]) == (False, None)
    me = _me(client, FREE)
    assert (me["active"], me["sees_offers"]) == (False, True)
    refused = _checkout(client, headers=FREE)
    assert (refused.status_code, refused.json()["detail"]) == (503, "plus_unavailable")


def test_plus_is_off_by_default():
    assert Settings().plus_enabled is False


def test_only_plus_owner_and_admin_learn_which_events_have_the_offer(client, db_session):
    with_offer = _event(
        client,
        title="With",
        free_drink=True,
        free_offer="Free tea for runners",
        tags="run;free drinks;gratis-essen",
    )
    without = _event(client, title="Without", tags="run")
    _grant_plus(client, db_session)
    _admin(client, db_session)

    def seen(headers, event):
        detail = client.get(f"/v1/events/{event['id']}", headers=headers).json()
        listed = next(
            row for row in client.get("/v1/events", headers=headers).json() if row["id"] == event["id"]
        )
        found = next(
            row
            for row in client.get(SEARCH, headers=headers).json()["events"]
            if row["title"] == event["name"]
        )
        # Only a single event carries its photo links, for who can edit it.
        assert {**detail, "media": None} == listed
        offer = tuple(detail[key] for key in ("free_food", "free_drink", "free_offer"))
        assert found["free_offer"] == detail["free_offer"]
        return offer, detail["tags"], found["tags"]

    hidden = (None, None, None)
    assert seen(FREE, with_offer) == (hidden, ["run"], ["free_entry", "run"])
    assert seen(FREE, without) == (hidden, ["run"], ["free_entry", "run"])
    all_tags = ["run", "free drinks", "gratis-essen"]
    for headers in (MEMBER, ADMIN, ORGANIZER):
        assert seen(headers, with_offer) == (
            (False, True, "Free tea for runners"),
            all_tags,
            ["free_entry", "free_drink", *all_tags],
        )
        assert seen(headers, without)[0] == (False, False, "")

    visitor = client.get(SEARCH).json()["events"]
    assert {(tuple(row["tags"]), row["free_offer"]) for row in visitor} == {(("free_entry", "run"), None)}


@pytest.mark.parametrize("tag", ["free_food", "free_drink", "free%20drinks"])
def test_filters_do_not_reveal_the_offer(client, db_session, tag):
    _event(client, free_food=True, free_drink=True, tags="free drinks")
    _grant_plus(client, db_session)

    def total(headers=None):
        return client.get(f"{SEARCH}&tags={tag}", headers=headers).json()["total"]

    assert (total(), total(FREE)) == (0, 0)
    assert (total(MEMBER), total(ORGANIZER)) == (1, 1)


def test_offer_interests_need_plus(client, db_session):
    interests = {"interests": ["sport", "free_food", "free_drink"]}
    refused = client.patch("/v1/users/me", json=interests, headers=MEMBER)
    assert (refused.status_code, refused.json()["detail"]) == (403, "plus_required")

    _grant_plus(client, db_session)
    saved = client.patch("/v1/users/me", json=interests, headers=MEMBER)
    assert saved.json()["profile"]["interests"] == interests["interests"]

    db_session.get(PlusSubscription, "sub_member").status = "canceled"
    db_session.commit()
    after = client.get("/v1/users/me", headers=MEMBER).json()
    assert after["profile"]["interests"] == ["sport"]


def test_import_moves_the_offer_out_of_the_public_description(client, db_session):
    response = _import(
        client,
        db_session,
        description="Lauf um den See. Glühwein gratis im Ziel. Anmeldung vor Ort.",
    )
    assert response.status_code == 200, response.json()
    [event] = response.json()["created"]
    assert (event["free_food"], event["free_drink"]) == (False, True)
    assert event["free_offer"] == "Glühwein gratis im Ziel."

    seen = client.get(f"/v1/events/{event['id']}", headers=FREE)
    assert seen.json()["description"] == "Lauf um den See. Anmeldung vor Ort."
    assert "gratis" not in seen.text
    assert "gratis" not in client.get(SEARCH, headers=FREE).text


def test_import_needs_the_phrase_that_says_it_is_free(client, db_session):
    refused = _import(client, db_session, description="Neujahrsapéro im Saal.", free_drink=1)
    assert refused.status_code == 422
    assert [error["field"] for error in refused.json()["errors"]] == ["free_drink"]

    unmarked = _import(client, db_session, description="Neujahrsapéro im Saal.")
    [event] = unmarked.json()["created"]
    assert (event["free_drink"], event["description"]) == (False, "Neujahrsapéro im Saal.")
    assert count_offers(db_session, **RAPPERSWIL) == 0

    stated = _import(client, db_session, free_drink=1, free_offer="Apéro offeriert")
    assert stated.json()["updated"][0]["free_drink"] is True
    assert count_offers(db_session, **RAPPERSWIL) == 1


def test_admin_edit_of_an_imported_event_keeps_the_rule(client, db_session):
    [event] = _import(client, db_session, description="Suppe.").json()["created"]
    url = f"/v1/events/{event['id']}"
    assert client.patch(url, json={"free_food": True}, headers=ADMIN).status_code == 422
    edited = client.patch(url, json={"description": "Lauf. Gratis Suppe."}, headers=ADMIN).json()
    assert (edited["description"], edited["free_offer"], edited["free_food"]) == ("Lauf.", "Gratis Suppe.", True)


# Count and sale


def test_count_is_one_number_for_the_zone(client, db_session):
    _event(client, free_food=True, free_drink=True)
    _event(client, free_drink=True, latitude=47.6)
    _event(client, title="No offer")
    _event(client, free_food=True, days=91)
    _event(client, free_food=True, active=0)
    _event(client, free_food=True, is_public=False)
    _event(client, free_food=True, latitude=46.2044, longitude=6.1432)
    ended = _event(client, free_food=True)
    row = db_session.get(Event, UUID(ended["id"]))
    row.starts_at = row.ends_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()

    for point in (RAPPERSWIL, {"lat": 47.2499, "lng": 8.7501}):
        body = client.get("/v1/plus/offers", params=point, headers=FREE).json()
        assert body["zone"] == {"count": 2}


def test_totals_count_every_date_on_the_whole_map(client, db_session):
    _event(client)
    _event(client, days=300)
    _event(client, free_food=True, free_drink=True, latitude=46.2044, longitude=6.1432)
    _event(client, free_drink=True, price_cents=1500)
    _event(client, price_cents=1500)
    _event(client, free_food=True, active=0)
    _event(client, free_food=True, is_public=False)
    ended = _event(client, free_food=True)
    row = db_session.get(Event, UUID(ended["id"]))
    row.starts_at = row.ends_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()

    for headers in (None, FREE):
        body = client.get("/v1/plus/offers", headers=headers).json()
        assert body["totals"] == {"free_entry": 3, "free_offer": 2}


def test_offers_are_public_and_the_count_is_not(client):
    body = client.get("/v1/plus/offers", params=RAPPERSWIL).json()
    assert body["currency"] == "CHF"
    assert body["prices"] == [
        {"interval": "month", "amount_cents": 490},
        {"interval": "year", "amount_cents": 3900},
    ]
    assert body["zone"] is None
    assert body["publishable_key"] is None


@pytest.mark.parametrize(
    ("value", "kept"),
    [("pk_test_a", "pk_test_a"), (" pk_live_a ", "pk_live_a"), ("sk_test_a", None), ("", None)],
)
def test_a_secret_key_is_never_published(value, kept):
    assert Settings(stripe_publishable_key=value).stripe_publishable_key == kept


def test_sale_opens_at_eight_events_on_all_of_fbx(client, fake_stripe):
    _offers(client, 6)
    _event(client, free_food=True, latitude=46.2044, longitude=6.1432)
    _event(client, free_food=True, days=91)
    closed = client.get("/v1/plus/offers").json()
    assert (closed["sale_open"], closed["sale_count"]) == (False, 7)
    assert closed["totals"]["free_offer"] == 8
    refused = _checkout(client)
    assert (refused.status_code, refused.json()["detail"]) == (409, "sale_closed")
    assert fake_stripe.requests == []

    _event(client, free_food=True, days=89, latitude=46.2044, longitude=6.1432)
    far = {"lat": 46.0, "lng": 9.0}
    offers = client.get("/v1/plus/offers", params=far, headers=FREE).json()
    assert (offers["sale_open"], offers["sale_count"], offers["zone"]) == (True, 8, {"count": 0})
    assert _checkout(client).status_code == 200


def test_checkout_needs_a_session_and_a_configured_stripe(client):
    _offers(client, 8)
    assert _checkout(client, headers=None).status_code == 401
    refused = _checkout(client)
    assert (refused.status_code, refused.json()["detail"]) == (503, "plus_unavailable")


def test_checkout_refuses_a_price_the_page_does_not_show(client, fake_stripe):
    _offers(client, 8)
    fake_stripe.add_price("price_month", 990, "month")
    refused = _checkout(client)
    assert (refused.status_code, refused.json()["detail"]) == (503, "plus_price_mismatch")
    assert fake_stripe.subscriptions == {}


# Paying, cancelling and renewing


@pytest.mark.parametrize(("interval", "amount"), [("month", "CHF 4.90"), ("year", "CHF 39.00")])
def test_only_the_paid_webhook_activates_plus(client, fake_stripe, interval, amount):
    _offers(client, 8)
    secret = _checkout(client, interval).json()["client_secret"]
    _deliver(client, fake_stripe)
    assert _me(client)["active"] is False

    fake_stripe.confirm(secret)
    assert _me(client)["active"] is False

    _deliver(client, fake_stripe)
    me = _me(client)
    assert (me["active"], me["sees_offers"], me["interval"]) == (True, True, interval)
    assert (me["cancel_at_period_end"], me["payment_failed"]) == (False, False)
    [email] = mailer.outbox
    assert (email.to, email.subject) == ("member@example.com", "Functional Box: fbx Plus payment received")
    assert amount in email.body
    assert "Invoice: FBX-" in email.body
    assert "stripe.com" not in email.body, "the invoice PDF shows the company address"
    assert email.html == mailer.render_html(email.subject, email.body)
    assert f'src="cid:{mailer.LOGO_CONTENT_ID}"' in email.html


def test_stripe_gets_no_email_address_and_no_hosted_page(client, fake_stripe):
    _offers(client, 8)
    _subscribe(client, fake_stripe)
    sent = json.dumps(fake_stripe.requests)
    assert "member@example.com" not in sent
    assert "checkout/sessions" not in sent
    assert "billing_portal" not in sent


def test_repeated_and_late_webhooks_change_nothing(client, fake_stripe):
    _offers(client, 8)
    secret = _checkout(client).json()["client_secret"]
    fake_stripe.confirm(secret)
    events = _deliver(client, fake_stripe)
    before = _me(client)
    assert before["active"]

    _deliver(client, fake_stripe, events)
    _deliver(client, fake_stripe, list(reversed(events)))
    assert _me(client) == before
    assert len(mailer.outbox) == 1


def test_a_live_key_takes_money_only_for_plus(client, fake_stripe, monkeypatch):
    monkeypatch.setattr(get_settings(), "stripe_secret_key", "sk_live_fake")
    for path, body in (
        ("/v1/platform/checkout", {"kind": "partner"}),
        ("/v1/billing/payment-method/setup", {}),
    ):
        refused = client.post(path, json=body, headers=MEMBER)
        assert (refused.status_code, refused.json()["detail"]) == (503, "payments_unavailable")
    ticket = client.post(
        f"/v1/events/{uuid4()}/orders", json={"amount_cents": 100, "locale": "en"}, headers=MEMBER
    )
    assert (ticket.status_code, ticket.json()["detail"]) == (503, "sellers_unavailable")
    assert fake_stripe.requests == []

    _offers(client, 8)
    _subscribe(client, fake_stripe)
    assert _me(client)["active"] is True


def test_second_checkout_reuses_the_unfinished_one(client, fake_stripe):
    _offers(client, 8)
    first = _checkout(client).json()
    assert _checkout(client).json() == first
    yearly = _checkout(client, "year").json()
    assert yearly != first
    statuses = [subscription["status"] for subscription in fake_stripe.subscriptions.values()]
    assert statuses == ["incomplete_expired", "incomplete"]


def test_an_account_with_plus_cannot_buy_again(client, fake_stripe):
    _offers(client, 8)
    fake_stripe.confirm(_checkout(client).json()["client_secret"])
    before_webhook = _checkout(client, "year")
    _deliver(client, fake_stripe)
    after_webhook = _checkout(client, "year")
    for refused in (before_webhook, after_webhook):
        assert (refused.status_code, refused.json()["detail"]) == (409, "already_plus")
    assert len(fake_stripe.subscriptions) == 1


@pytest.mark.parametrize("gone", ["deleted", "other_keys"])
def test_checkout_replaces_a_customer_stripe_no_longer_has(client, fake_stripe, db_session, gone):
    _offers(client, 8)
    _checkout(client)
    old = db_session.get(User, "member").plus_customer_id
    fake_stripe.subscriptions.clear()
    fake_stripe.events.clear()
    if gone == "deleted":
        fake_stripe.customers[old] = {"id": old, "object": "customer", "deleted": True}
    else:
        del fake_stripe.customers[old]

    _subscribe(client, fake_stripe)
    assert _me(client)["active"] is True
    db_session.expire_all()
    assert db_session.get(User, "member").plus_customer_id != old


@pytest.mark.parametrize("interval", ["month", "year"])
def test_cancel_keeps_access_until_the_period_ends(client, fake_stripe, db_session, interval):
    _offers(client, 8)
    subscription = _subscribe(client, fake_stripe, interval)
    mailer.outbox.clear()

    answer = client.post("/v1/plus/cancel", headers=MEMBER).json()
    assert (answer["active"], answer["cancel_at_period_end"]) == (True, True)
    assert _me(client) == answer, "the page must not wait for the webhook"
    assert not mailer.outbox
    events = _deliver(client, fake_stripe)
    _deliver(client, fake_stripe, events)
    assert _me(client) == answer
    [email] = mailer.outbox
    assert email.subject == "Functional Box: fbx Plus cancelled"

    fake_stripe.renew(subscription)
    _deliver(client, fake_stripe)
    me = _me(client)
    assert (me["active"], me["sees_offers"], me["interval"]) == (False, False, None)
    assert _checkout(client).status_code == 200


def test_cancelled_access_ends_even_if_the_last_webhook_is_lost(client, db_session):
    _grant_plus(client, db_session)
    row = db_session.get(PlusSubscription, "sub_member")
    row.cancel_at_period_end = True
    db_session.commit()
    assert _me(client)["active"] is True
    row.current_period_end = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    assert _me(client)["active"] is False


def test_resume_keeps_the_plan(client, fake_stripe):
    _offers(client, 8)
    _subscribe(client, fake_stripe)
    client.post("/v1/plus/cancel", headers=MEMBER)
    answer = client.post("/v1/plus/resume", headers=MEMBER).json()
    assert answer["cancel_at_period_end"] is False
    assert _me(client) == answer
    _deliver(client, fake_stripe)
    assert _me(client) == answer


def test_failed_renewal_is_paid_with_a_new_card(client, fake_stripe):
    _offers(client, 8)
    subscription = _subscribe(client, fake_stripe)
    mailer.outbox.clear()
    fake_stripe.renew(subscription, declined=True)
    _deliver(client, fake_stripe, _deliver(client, fake_stripe))
    me = _me(client)
    assert (me["active"], me["sees_offers"], me["payment_failed"]) == (False, False, True)
    [email] = mailer.outbox
    assert email.subject == "Functional Box: your fbx Plus renewal was not paid"

    form = client.post("/v1/plus/payment-method", headers=MEMBER).json()
    assert form["intent"] == "payment"
    fake_stripe.confirm(form["client_secret"], "5556")
    _deliver(client, fake_stripe)
    assert _me(client)["active"] is True
    assert client.get("/v1/plus/payment-method", headers=MEMBER).json()["last4"] == "5556"


def test_card_change_does_not_charge(client, fake_stripe):
    _offers(client, 8)
    _subscribe(client, fake_stripe)
    mailer.outbox.clear()
    form = client.post("/v1/plus/payment-method", headers=MEMBER).json()
    intent_id = form["client_secret"].removesuffix("_secret_x")
    body = {"setup_intent_id": intent_id}
    assert form["intent"] == "setup"
    assert client.put("/v1/plus/payment-method", json=body, headers=MEMBER).status_code == 409

    fake_stripe.confirm(form["client_secret"], "4444")
    assert client.put("/v1/plus/payment-method", json=body, headers=MEMBER).status_code == 204
    _deliver(client, fake_stripe)
    assert client.get("/v1/plus/payment-method", headers=MEMBER).json()["last4"] == "4444"
    assert not mailer.outbox


def test_a_card_confirmed_by_another_account_is_refused(client, fake_stripe):
    _offers(client, 8)
    _subscribe(client, fake_stripe, headers=FREE)
    _subscribe(client, fake_stripe)
    form = client.post("/v1/plus/payment-method", headers=FREE).json()
    fake_stripe.confirm(form["client_secret"])
    body = {"setup_intent_id": form["client_secret"].removesuffix("_secret_x")}
    assert client.put("/v1/plus/payment-method", json=body, headers=MEMBER).status_code == 409


def test_a_declined_first_payment_sends_no_email(client, fake_stripe):
    _offers(client, 8)
    fake_stripe.confirm(_checkout(client).json()["client_secret"], DECLINED_CARD)
    _deliver(client, fake_stripe)
    assert not mailer.outbox
    assert _me(client)["payment_failed"] is False


@pytest.mark.parametrize("path", ["cancel", "resume", "payment-method"])
def test_management_needs_plus(client, fake_stripe, path):
    assert client.post(f"/v1/plus/{path}").status_code == 401
    assert client.post(f"/v1/plus/{path}", headers=FREE).status_code == 404


def test_webhook_refuses_a_missing_or_wrong_signature(client, fake_stripe):
    _offers(client, 8)
    fake_stripe.confirm(_checkout(client).json()["client_secret"])
    payload, headers = sign(fake_stripe.events[-1])
    for bad in ({}, {"Stripe-Signature": headers["Stripe-Signature"][:-4] + "0000"}):
        assert client.post("/v1/webhooks/stripe", content=payload, headers=bad).status_code == 400
    assert _me(client)["active"] is False


def test_unsigned_plus_event_is_refused_without_stripe(client):
    client.get("/v1/users/me", headers=MEMBER)
    event = {
        "type": "customer.subscription.updated",
        "data": {
            "object": {
                "id": "sub_forged",
                "status": "active",
                "metadata": {"fbx_checkout_kind": "plus", "fbx_user_id": "member"},
            }
        },
    }
    assert client.post("/v1/webhooks/stripe", content=json.dumps(event)).status_code == 400
    assert _me(client)["active"] is False


def test_a_failed_email_is_sent_when_stripe_repeats_the_event(client, fake_stripe, monkeypatch):
    _offers(client, 8)
    fake_stripe.confirm(_checkout(client).json()["client_secret"])
    paid = fake_stripe.events[-1]
    payload, headers = sign(paid)

    def refuse(*_args):
        raise RuntimeError("Resend unreachable")

    with monkeypatch.context() as patch:
        patch.setattr("fbx_platform.plus_mail.send_email", refuse)
        with pytest.raises(RuntimeError):
            client.post("/v1/webhooks/stripe", content=payload, headers=headers)
    assert _me(client)["active"] is True
    _deliver(client, fake_stripe, [paid])
    assert len(mailer.outbox) == 1


# New events near a member


def _live_at(db_session, uid, lat, lng):
    profile = db_session.get(UserProfile, uid)
    profile.location_latitude, profile.location_longitude = lat, lng
    db_session.commit()


def test_members_hear_once_about_a_new_offer_nearby(client, db_session):
    _grant_plus(client, db_session)
    _grant_plus(client, db_session, ORGANIZER)
    client.get("/v1/users/me", headers=FREE)
    for uid in ("member", "organizer", "free-user"):
        _live_at(db_session, uid, 47.2, 8.8)
    _event(client, title="Plain run")
    _event(client, title="Far away", free_food=True, latitude=46.2044, longitude=6.1432)
    near = _event(
        client,
        title="Soup https://phish.example run",
        location="Seequai",
        free_food=True,
        free_offer="Free soup",
    )

    assert send_new_offers(db_session) == 1
    assert send_new_offers(db_session) == 0
    [email] = mailer.outbox
    assert email.to == "member@example.com"
    assert email.subject == "Functional Box: 1 new event with free food or drinks near you"
    assert "Soup run" in email.body and "Free soup" in email.body and "Seequai" in email.body
    assert "phish" not in email.body and "Far away" not in email.body
    assert email.html == mailer.render_html(email.subject, email.body)

    after = client.get(f"/v1/events/{near['id']}", headers=FREE).json()
    assert after["updated_at"] == near["updated_at"]


def test_a_failed_digest_is_tried_again(client, db_session, monkeypatch):
    _grant_plus(client, db_session)
    _live_at(db_session, "member", 47.2, 8.8)
    _event(client, free_food=True)
    with monkeypatch.context() as patch:
        patch.setattr("fbx_platform.plus_mail.send_email", lambda *_: 1 / 0)
        assert send_new_offers(db_session) == 0
    assert send_new_offers(db_session) == 1


# Setup command


def test_setup_command_reuses_the_test_prices(fake_stripe, capsys):
    assert cli.main(["setup-plus-stripe"]) == 0
    first = capsys.readouterr().out
    assert cli.main(["setup-plus-stripe"]) == 0
    assert capsys.readouterr().out == first
    assert first.startswith("STRIPE_PLUS_MONTH_PRICE_ID=price_")
    assert "sk_test" not in first
    created = [price for price in fake_stripe.prices.values() if price["lookup_key"]]
    assert [(p["unit_amount"], p["currency"]) for p in created] == [(490, "chf"), (3900, "chf")]


def test_setup_command_refuses_a_live_key(fake_stripe, monkeypatch, capsys):
    monkeypatch.setattr(get_settings(), "stripe_secret_key", "sk_live_fake")
    assert cli.main(["setup-plus-stripe"]) == 2
    assert "sk_live" not in capsys.readouterr().err
    assert fake_stripe.requests == []
