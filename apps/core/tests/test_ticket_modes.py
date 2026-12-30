"""The four ways to sell a ticket, and paying the seller out after the event."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from fbx_platform import account_closure, mailer
from fbx_platform.models import Event, EventStatus, Order, TicketPayout, User
from fbx_platform.ticket_payouts import release_payouts
from fbx_platform.ticket_sales import parse_twint_link
from test_tickets import BUYER, OTHER, SELLER, _clear_outbox, _order, _pay, _sale, _users, fake  # noqa: F401

LINK = "https://go.twint.ch/1/e/tw?tw=acq.5BTv-abc_DEF."
SEARCH = "/v1/events/search?lat=46.2044&lng=6.1432&radius=5"


def _event(client, db_session, tickets, headers=SELLER, **changes):
    _users(client, db_session)
    start = datetime.now(timezone.utc) + timedelta(days=3)
    body = {
        "title": "Lake run",
        "from_datetime": start.isoformat(),
        "to_datetime": (start + timedelta(hours=2)).isoformat(),
        "price_cents": 2550,
        "currency": "CHF",
        "status": "published",
        "tickets": tickets,
        "latitude": 46.2044,
        "longitude": 6.1432,
        **changes,
    }
    return client.post("/v1/events", json=body, headers=headers)


def _reserve(client, event_id, amount=2550, headers=BUYER, locale="en"):
    return client.post(
        f"/v1/events/{event_id}/reservations",
        json={"amount_cents": amount, "locale": locale},
        headers=headers,
    )


def _end(db_session, event_id, days_ago):
    event = db_session.get(Event, UUID(event_id))
    event.ends_at = datetime.now(timezone.utc) - timedelta(days=days_ago)
    event.starts_at = event.ends_at - timedelta(hours=2)
    event.status = EventStatus.archived
    event.expired_at = event.ends_at
    for order in db_session.query(Order).filter(Order.event_id == event.id):
        order.event_ends_at = event.ends_at
    db_session.commit()


# Commission


@pytest.mark.parametrize(
    "on_top,bps,visitor,commission,seller",
    [
        (False, 1000, 10000, 1000, 9000),
        (True, 1000, 11000, 1000, 10000),
        (True, 1250, 11250, 1250, 10000),
        (False, 5000, 10000, 5000, 5000),
    ],
)
def test_who_pays_the_commission(client, db_session, fake, on_top, bps, visitor, commission, seller):
    tickets = {"mode": "fbx", "commission_bps": bps, "fee_on_top": on_top}
    event, _ = _sale(client, db_session, fake, tickets=tickets)
    # The visitor sees the full price everywhere, before the checkout too.
    assert client.get(SEARCH).json()["events"][0]["price_cents"] == visitor
    assert client.get(f"/v1/events/{event['id']}/page").json()["price_cents"] == visitor
    assert client.get(f"/v1/events/{event['id']}/ticket", headers=BUYER).json()["price_cents"] == visitor
    started = _order(client, event["id"], amount=visitor).json()
    _pay(client, fake, started["client_secret"])
    invoice = next(iter(fake.invoices.values()))
    assert (invoice["total"], invoice["application_fee_amount"]) == (visitor, commission)
    sales = client.get(f"/v1/events/{event['id']}/sales", headers=SELLER).json()
    assert sales["sales"]["visitors_cents"] == visitor
    assert sales["sales"]["commission_cents"] == commission
    assert sales["sales"]["seller_cents"] == seller == fake.available["acct_seller"]
    assert sales["orders"][0]["name"] == "Buyer"
    assert "buyer@example.com" not in str(sales)


@pytest.mark.parametrize("bps", [999, 0, 5001, None, "1000", True])
def test_the_commission_has_limits(client, db_session, fake, bps):
    event, _ = _sale(client, db_session, fake)
    refused = client.patch(
        f"/v1/events/{event['id']}",
        json={"tickets": {"mode": "fbx", "commission_bps": bps}},
        headers=SELLER,
    )
    assert refused.status_code == 422
    assert refused.json()["errors"][0]["field"] == "commission_bps"


def test_card_sales_need_a_seller_account(client, db_session, fake):
    refused = _event(client, db_session, {"mode": "fbx", "commission_bps": 1000})
    assert refused.status_code == 422
    assert refused.json()["errors"][0]["field"] == "tickets"


# TWINT


def test_the_visitor_pays_the_organizer_by_twint(client, db_session, fake):
    created = _event(client, db_session, {"mode": "twint", "url": f"{LINK}&amount=1.00&trxInfo=x"})
    assert created.status_code == 201, created.text
    event = created.json()
    assert event["tickets"]["url"] == LINK
    assert client.get(SEARCH).json()["events"][0]["ticket"] == {
        "event_id": event["id"],
        "mode": "twint",
        "seller_name": "Lake Events",
        "url": None,
    }
    held = _reserve(client, event["id"], locale="de")
    assert held.status_code == 200, held.text
    held = held.json()
    assert held["pay_url"] == f"{LINK}&amount=25.50&trxInfo={held['code']}"
    assert _reserve(client, event["id"]).json()["id"] == held["id"]
    assert len(mailer.outbox) == 1
    assert "CHF 25.50 mit TWINT" in mailer.outbox[0].body
    path = f"/v1/reservations/{held['id']}"
    # The visitor cannot say that it is paid.
    assert client.post(f"{path}/paid", headers=BUYER).status_code == 404
    assert client.post(f"{path}/paid", headers=SELLER).status_code == 204
    assert client.post(f"{path}/paid", headers=SELLER).status_code == 204
    assert len(mailer.outbox) == 2
    shown = client.get(f"/v1/events/{event['id']}/ticket", headers=BUYER).json()["reservation"]
    assert (shown["status"], shown["pay_url"]) == ("paid", None)
    assert client.post(f"{path}/cancel", headers=BUYER).json()["detail"] == "already_paid"
    # fbx took no money and earned nothing.
    assert not fake.invoices
    sales = client.get(f"/v1/events/{event['id']}/sales", headers=SELLER).json()
    assert (sales["sales"]["count"], sales["reservations"][0]["code"]) == (0, held["code"])


@pytest.mark.parametrize(
    "link",
    [
        "",
        "+41791234567",
        "http://go.twint.ch/1/e/tw?tw=acq.5BTv-",
        "https://go.twint.ch.evil.com/1/e/tw?tw=acq.5BTv-",
        "https://evil.com@go.twint.ch/1/e/tw?tw=acq.5BTv-",
        "https://go.twint.ch/other?tw=acq.5BTv-",
        "https://go.twint.ch/1/e/tw?tw=p2p.5BTv-",
        "https://go.twint.ch/1/e/tw?tw=acq.5BTv-%26amount=1",
        "https://go.twint.ch/1/e/tw",
        "https://[",
    ],
)
def test_only_a_business_payment_link_is_taken(link):
    assert parse_twint_link(link) is None


def test_a_wrong_twint_link_is_refused_in_the_form(client, db_session, fake):
    refused = _event(client, db_session, {"mode": "twint", "url": "https://example.com"})
    assert refused.status_code == 422
    assert refused.json()["errors"][0]["field"] == "ticket_url"
    euro = _event(client, db_session, {"mode": "twint", "url": LINK}, currency="EUR")
    assert euro.json()["errors"][0]["field"] == "currency"
    free = _event(client, db_session, {"mode": "twint", "url": LINK}, price_cents=0)
    assert free.json()["errors"][0]["field"] == "price_cents"


# Reservation


def test_places_are_held_and_given_back(client, db_session, fake):
    event = _event(client, db_session, {"mode": "on_site"}, member_limit=1).json()
    held = _reserve(client, event["id"]).json()
    assert held["pay_url"] is None
    assert _reserve(client, event["id"], headers=OTHER).json()["detail"] == "sold_out"
    assert client.get(f"/v1/events/{event['id']}/ticket", headers=OTHER).json()["unavailable"] == "sold_out"
    path = f"/v1/reservations/{held['id']}/cancel"
    assert client.post(path, headers=OTHER).status_code == 404
    assert client.post(path, headers=BUYER).status_code == 204
    assert client.post(f"/v1/reservations/{held['id']}/paid", headers=SELLER).status_code == 409
    second = _reserve(client, event["id"], headers=OTHER).json()
    mailer.outbox.clear()
    assert client.post(f"/v1/reservations/{second['id']}/cancel", headers=SELLER).status_code == 204
    assert mailer.outbox[0].to == "other@example.com"
    assert "canceled" in mailer.outbox[0].subject


@pytest.mark.parametrize("price", [0, None])
def test_a_place_can_be_free_or_without_a_price(client, db_session, fake, price):
    event = _event(client, db_session, {"mode": "on_site"}, price_cents=price).json()
    assert _reserve(client, event["id"], amount=price).status_code == 200
    assert "CHF" not in mailer.outbox[0].body


def test_what_stops_a_reservation(client, db_session, fake):
    event = _event(client, db_session, {"mode": "on_site"}).json()
    assert _reserve(client, event["id"], amount=1).json()["detail"] == "price_changed"
    assert _reserve(client, event["id"], headers=SELLER).json()["detail"] == "own_event"
    assert _order(client, event["id"], amount=2550).json()["detail"] == "not_on_sale"
    client.patch(f"/v1/events/{event['id']}", json={"tickets": None}, headers=SELLER)
    assert client.get("/v1/events?mine=true", headers=SELLER).json()[0]["has_sales"] is False
    assert _reserve(client, event["id"]).json()["detail"] == "not_on_sale"
    assert client.get(SEARCH).json()["events"][0]["ticket"] is None


def test_nothing_is_open_where_stripe_is_live(client, db_session, fake, monkeypatch):
    from fbx_platform.config import get_settings

    event = _event(client, db_session, {"mode": "on_site"}).json()
    monkeypatch.setattr(get_settings(), "stripe_secret_key", "sk_live_fake")
    assert client.get(SEARCH).json()["events"][0]["ticket"] is None
    assert _reserve(client, event["id"]).status_code == 503


def test_a_held_place_keeps_the_event_and_the_organizers_account(client, db_session, fake):
    event = _event(client, db_session, {"mode": "on_site"}).json()
    held = _reserve(client, event["id"]).json()
    assert client.delete(f"/v1/events/{event['id']}", headers=SELLER).status_code == 409
    client.patch(f"/v1/events/{event['id']}", json={"tickets": None}, headers=SELLER)
    assert client.get("/v1/events?mine=true", headers=SELLER).json()[0]["has_sales"] is True
    seller, buyer = db_session.get(User, "seller"), db_session.get(User, "buyer")
    assert account_closure.blocked_by(db_session, seller) == "business"
    assert account_closure.preview(db_session, buyer).tickets == 1
    client.post(f"/v1/reservations/{held['id']}/cancel", headers=SELLER)
    assert account_closure.blocked_by(db_session, seller) is None
    assert client.delete(f"/v1/events/{event['id']}", headers=SELLER).status_code == 204


def test_only_the_organizer_sees_the_sales(client, db_session, fake):
    event = _event(client, db_session, {"mode": "on_site"}).json()
    assert client.get(f"/v1/events/{event['id']}/sales", headers=BUYER).status_code == 404
    assert client.get(f"/v1/events/{event['id']}", headers=BUYER).json()["tickets"] is None


# Another ticket shop


def test_a_link_to_another_shop(client, db_session, fake):
    shop = "https://eventfrog.ch/de/p/lake-run.html?x=1"
    event = _event(client, db_session, {"mode": "external", "url": shop}, currency="EUR")
    assert event.status_code == 201, event.text
    assert client.get(SEARCH).json()["events"][0]["ticket"]["url"] == shop
    assert _reserve(client, event.json()["id"]).json()["detail"] == "not_on_sale"


@pytest.mark.parametrize(
    "link",
    ["", "http://shop.ch", "javascript:alert(1)", "https://user:pw@shop.ch", "https://localhost/x", "https://127.0.0.1", "https://shop.ch:8080/", "https://shop.ch\\@evil.com"],
)
def test_an_unsafe_shop_link_is_refused(client, db_session, fake, link):
    refused = _event(client, db_session, {"mode": "external", "url": link})
    assert refused.status_code == 422
    assert refused.json()["errors"][0]["field"] == "ticket_url"


# Payouts


def _two_sales(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    ids = []
    for headers in (BUYER, OTHER):
        started = _order(client, event["id"], headers=headers).json()
        _pay(client, fake, started["client_secret"])
        ids.append(started["order_id"])
    return event, ids


def test_the_seller_is_paid_once_three_days_after_the_event(client, db_session, fake):
    event, _ = _two_sales(client, db_session, fake)
    assert release_payouts(db_session) == 0
    _end(db_session, event["id"], days_ago=2.9)
    assert release_payouts(db_session) == 0
    _end(db_session, event["id"], days_ago=3.1)
    assert release_payouts(db_session) == 1
    assert release_payouts(db_session) == 0
    (sent,) = fake.payouts.values()
    assert (sent["amount"], sent["account"]) == (18000, "acct_seller")
    assert fake.available["acct_seller"] == 0
    sent["status"] = "paid"
    release_payouts(db_session)
    sales = client.get(f"/v1/events/{event['id']}/sales", headers=SELLER).json()
    assert {order["payout"] for order in sales["orders"]} == {"paid"}


def test_refunded_and_disputed_money_is_not_paid_out(client, db_session, fake):
    event, ids = _two_sales(client, db_session, fake)
    refunded, disputed = (db_session.get(Order, UUID(id)) for id in ids)
    fake.refunded[refunded.stripe_payment_intent_id] = 10000
    fake.disputed.add(disputed.stripe_payment_intent_id)
    _end(db_session, event["id"], days_ago=4)
    assert release_payouts(db_session) == 0
    assert not fake.payouts
    assert (refunded.status, disputed.status, disputed.payout_id) == ("refunded", "paid", None)
    assert client.get(f"/v1/orders/{ids[0]}", headers=BUYER).json()["status"] == "refunded"


def test_a_payout_waits_until_stripe_releases_the_money(client, db_session, fake):
    event, _ = _two_sales(client, db_session, fake)
    _end(db_session, event["id"], days_ago=4)
    fake.available["acct_seller"] = 17999
    assert release_payouts(db_session) == 0
    fake.available["acct_seller"] = 18000
    assert release_payouts(db_session) == 1
    assert db_session.query(TicketPayout).count() == 1


def test_a_refused_payout_is_tried_again_with_a_new_key(client, db_session, fake):
    event, _ = _two_sales(client, db_session, fake)
    _end(db_session, event["id"], days_ago=4)
    fake.refuse_path = "/v1/payouts"
    assert release_payouts(db_session) == 0
    fake.refuse_path = None
    assert release_payouts(db_session) == 1


def test_a_crash_after_stripe_paid_does_not_pay_twice(client, db_session, fake):
    event, _ = _two_sales(client, db_session, fake)
    _end(db_session, event["id"], days_ago=4)
    release_payouts(db_session)
    payout = db_session.query(TicketPayout).one()
    payout.stripe_payout_id, payout.status = None, "waiting"
    db_session.commit()
    fake.available["acct_seller"] = 50000
    release_payouts(db_session)
    assert len(fake.payouts) == 1
    assert payout.stripe_payout_id in fake.payouts


def test_an_event_taken_down_or_moved_earlier_brings_no_money(client, db_session, fake):
    event, ids = _two_sales(client, db_session, fake)
    stored = db_session.get(Event, UUID(event["id"]))
    stored.starts_at = datetime.now(timezone.utc) - timedelta(days=9)
    stored.ends_at = datetime.now(timezone.utc) - timedelta(days=8)
    db_session.commit()
    assert release_payouts(db_session) == 0
    _end(db_session, event["id"], days_ago=4)
    stored.expired_at = None
    db_session.commit()
    assert release_payouts(db_session) == 0
    assert not fake.payouts


def test_a_sold_event_cannot_move_beyond_what_stripe_holds(client, db_session, fake):
    event, _ = _two_sales(client, db_session, fake)
    late = datetime.now(timezone.utc) + timedelta(days=81)
    body = {"from_datetime": (late - timedelta(hours=1)).isoformat(), "to_datetime": late.isoformat()}
    refused = client.patch(f"/v1/events/{event['id']}", json=body, headers=SELLER)
    assert refused.status_code == 422
    assert refused.json()["errors"][0]["field"] == "to_datetime"


# What the event form may offer


def _options(client, headers=SELLER):
    return client.get("/v1/ticket-options", headers=headers).json()


def test_the_form_learns_which_ways_are_open(client, db_session, fake, monkeypatch):
    from fbx_platform.config import get_settings
    from fbx_platform.models import ConnectSeller

    _sale(client, db_session, fake)
    assert _options(client) == {"open": True, "card": "ready"}
    assert _options(client, BUYER) == {"open": True, "card": "no_account"}
    seller = db_session.query(ConnectSeller).one()
    seller.card_payments_status = "pending"
    db_session.commit()
    assert _options(client) == {"open": True, "card": "pending"}
    monkeypatch.setattr(get_settings(), "stripe_secret_key", "sk_live_fake")
    assert _options(client) == {"open": False, "card": "unavailable"}
    assert client.get("/v1/ticket-options").status_code == 401


def test_only_card_sales_need_the_connect_webhook(client, db_session, fake, monkeypatch):
    from fbx_platform.config import get_settings

    by_card, _ = _sale(client, db_session, fake)
    event = _event(client, db_session, {"mode": "on_site"}, title="Hill run").json()
    monkeypatch.setattr(get_settings(), "stripe_connect_webhook_secret", None)
    assert _options(client) == {"open": True, "card": "unavailable"}
    shown = {item["title"]: item["ticket"] for item in client.get(SEARCH).json()["events"]}
    assert shown.pop("Hill run")["mode"] == "on_site"
    assert list(shown.values()) == [None]
    assert _reserve(client, event["id"]).status_code == 200
    page = client.get(f"/v1/events/{by_card['id']}/ticket", headers=BUYER)
    assert page.json()["unavailable"] == "not_on_sale"
