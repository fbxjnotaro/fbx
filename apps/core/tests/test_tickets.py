import re
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
import stripe
from fastapi import HTTPException

from fake_stripe import DECLINED_CARD, WEBHOOK_SECRET, FakeStripe, sign
from fbx_platform import account_closure, mailer
from fbx_platform.config import get_settings
from fbx_platform.models import Business, ConnectSeller, Event, Order, User, UserRole, UserStatus
from fbx_platform.connect_sellers import ticket_client
from fbx_platform.ticket_orders import cancel_expired_orders, start_order

SELLER = {"X-Test-Uid": "seller", "X-Test-Email": "seller@example.com", "X-Test-Name": "Lake Events"}
BUYER = {"X-Test-Uid": "buyer", "X-Test-Email": "buyer@example.com", "X-Test-Name": "Buyer"}
OTHER = {"X-Test-Uid": "other", "X-Test-Email": "other@example.com"}
GENEVA = {"latitude": 46.2044, "longitude": 6.1432}
CARD = {"mode": "fbx", "commission_bps": 1000}


@pytest.fixture(autouse=True)
def _clear_outbox():
    mailer.outbox.clear()


@pytest.fixture()
def fake(monkeypatch):
    fake = FakeStripe()
    monkeypatch.setattr("stripe._stripe_client.DEFAULT_API_BASE", fake.serve())
    monkeypatch.setattr(stripe, "api_base", fake.base)
    for name, value in {
        "stripe_secret_key": "sk_test_fake",
        "stripe_publishable_key": "pk_test_fake",
        "stripe_webhook_secret": WEBHOOK_SECRET,
        "stripe_connect_webhook_secret": "whsec_connect",
        "ticket_commission_bps": 1000,
    }.items():
        monkeypatch.setattr(get_settings(), name, value)
    yield fake
    fake.close()


def _users(client, db_session):
    for headers in (SELLER, BUYER, OTHER):
        client.get("/v1/users/me", headers=headers)


def _sale(client, db_session, fake, **event_changes):
    _users(client, db_session)
    business = Business(
        owner_id="seller",
        title="Lake Events",
        email="seller@example.com",
        legal_name="Lake Events GmbH",
        street="Seestrasse 1",
        postal_code="8001",
        city="Zürich",
        uid="CHE-123.456.788",
        vat_rate_bps=810,
    )
    db_session.add(business)
    db_session.flush()
    db_session.add(
        ConnectSeller(
            business_id=business.id,
            stripe_account_id="acct_seller",
            card_payments_status="active",
            transfers_status="active",
        )
    )
    db_session.commit()
    start = datetime.now(timezone.utc) + timedelta(days=3)
    body = {
        "title": "Lake run",
        "from_datetime": start.isoformat(),
        "to_datetime": (start + timedelta(hours=2)).isoformat(),
        "price_cents": 10000,
        "currency": "CHF",
        "tickets": CARD,
        "status": "published",
        **GENEVA,
        **event_changes,
    }
    created = client.post("/v1/events", json=body, headers=SELLER)
    assert created.status_code == 201, created.text
    return created.json(), business


def _order(client, event_id, amount=10000, locale="en", headers=BUYER):
    return client.post(
        f"/v1/events/{event_id}/orders",
        json={"amount_cents": amount, "locale": locale},
        headers=headers,
    )


def _pay(client, fake, secret, last4="4242"):
    answer = fake.confirm(secret, last4)
    if "error" in answer:
        return answer
    event = next(item for item in reversed(fake.events) if item["type"] == "invoice.paid")
    payload, headers = sign(event)
    posted = client.post("/v1/webhooks/stripe", content=payload, headers=headers)
    assert posted.status_code == 200, posted.text
    return answer


def test_a_buyer_pays_and_gets_the_invoice(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"])
    assert started.status_code == 200, started.text
    assert started.headers["Cache-Control"] == "no-store"
    order_id = started.json()["order_id"]
    pending = client.get(f"/v1/orders/{order_id}", headers=BUYER).json()
    assert pending["status"] == "pending"
    assert client.get(f"/v1/orders/{order_id}/invoice.pdf", headers=BUYER).status_code == 409
    _pay(client, fake, started.json()["client_secret"])
    paid = client.get(f"/v1/orders/{order_id}", headers=BUYER).json()
    assert paid["status"] == "paid"
    assert paid["amount_cents"] == 10000
    assert paid["vat_cents"] == 749
    assert paid["vat_rate_bps"] == 810
    pdf = client.get(f"/v1/orders/{order_id}/invoice.pdf", headers=BUYER)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert len(mailer.outbox) == 1
    invoice = next(iter(fake.invoices.values()))
    assert invoice["issuer"] == {"type": "account", "account": "acct_seller"}
    assert invoice["on_behalf_of"] == "acct_seller"
    assert invoice["transfer_data"] == {"destination": "acct_seller"}
    assert invoice["application_fee_amount"] == 1000
    item = next(iter(fake.invoiceitems.values()))
    assert item["amount"] == 10000
    stored = db_session.get(Order, UUID(order_id))
    assert stored.commission_cents == 1000


def test_the_same_paid_event_is_handled_once(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"]).json()
    fake.confirm(started["client_secret"])
    paid = next(item for item in fake.events if item["type"] == "invoice.paid")
    payload, headers = sign(paid)
    assert client.post("/v1/webhooks/stripe", content=payload, headers=headers).status_code == 200
    assert client.post("/v1/webhooks/stripe", content=payload, headers=headers).status_code == 200
    other = dict(paid)
    other["id"] = "evt_other"
    payload, headers = sign(other)
    assert client.post("/v1/webhooks/stripe", content=payload, headers=headers).status_code == 200
    assert len(mailer.outbox) == 1
    forged = {
        "id": "evt_forged",
        "type": "invoice.paid",
        "data": {
            "object": {
                "id": "in_forged",
                "metadata": {"fbx_checkout_kind": "ticket", "fbx_order_id": started["order_id"]},
            }
        },
    }
    payload, headers = sign(forged)
    client.post("/v1/webhooks/stripe", content=payload, headers=headers)
    assert client.get(f"/v1/orders/{started['order_id']}", headers=BUYER).json()["status"] == "paid"


def test_a_second_post_returns_the_same_secret(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    first = _order(client, event["id"]).json()
    second = _order(client, event["id"]).json()
    assert first == second
    fake.confirm(first["client_secret"])
    processing = _order(client, event["id"])
    assert (processing.status_code, processing.json()["detail"]) == (409, "payment_processing")
    paid = next(item for item in fake.events if item["type"] == "invoice.paid")
    payload, headers = sign(paid)
    client.post("/v1/webhooks/stripe", content=payload, headers=headers)
    bought = _order(client, event["id"])
    assert (bought.status_code, bought.json()["detail"]) == (409, "already_bought")


def test_a_declined_card_can_be_retried(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"]).json()
    declined = fake.confirm(started["client_secret"], DECLINED_CARD)
    assert declined["error"]["code"] == "card_declined"
    again = _order(client, event["id"]).json()
    assert again["order_id"] == started["order_id"]
    _pay(client, fake, again["client_secret"])
    assert db_session.query(Order).count() == 1


@pytest.mark.parametrize(
    "path",
    ["/v1/tax_rates", "/v1/customers", "/v1/invoices", "/v1/invoiceitems"],
)
def test_stripe_failure_then_the_next_click_works(client, db_session, fake, path):
    event, _ = _sale(client, db_session, fake)
    fake.refuse_path = path
    failed = _order(client, event["id"])
    assert failed.status_code == 502
    fake.refuse_path = None
    started = _order(client, event["id"])
    assert started.status_code == 200, started.text


def test_a_price_change_voids_the_old_invoice(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    first = _order(client, event["id"]).json()
    client.patch(f"/v1/events/{event['id']}", json={"price_cents": 12000}, headers=SELLER)
    changed = _order(client, event["id"], amount=10000)
    assert (changed.status_code, changed.json()["detail"]) == (409, "price_changed")
    second = _order(client, event["id"], amount=12000)
    assert second.status_code == 200, second.text
    assert second.json()["order_id"] != first["order_id"]
    statuses = {invoice["status"] for invoice in fake.invoices.values()}
    assert "void" in statuses and "open" in statuses


def test_each_sale_rule(client, db_session, fake):
    event, business = _sale(client, db_session, fake)
    far = datetime.now(timezone.utc) + timedelta(days=80, minutes=1)
    too_far = client.post(
        "/v1/events",
        json={
            "title": "Far",
            "from_datetime": far.isoformat(),
            "to_datetime": (far + timedelta(hours=1)).isoformat(),
            "price_cents": 10000,
            "currency": "CHF",
            "tickets": CARD,
            "status": "published",
            **GENEVA,
        },
        headers=SELLER,
    )
    assert too_far.status_code == 201, too_far.text
    too_far = too_far.json()
    stored = db_session.get(Event, UUID(event["id"]))
    stored.status = "draft"
    db_session.commit()
    assert _order(client, event["id"]).json()["detail"] == "not_on_sale"
    stored.status = "published"
    stored.is_public = False
    db_session.commit()
    assert _order(client, event["id"]).json()["detail"] == "not_on_sale"
    stored.is_public = True
    stored.currency = "EUR"
    db_session.commit()
    assert _order(client, event["id"]).json()["detail"] == "not_on_sale"
    stored.currency = "CHF"
    for price in (0, None):
        stored.price_cents = price
        db_session.commit()
        assert _order(client, event["id"]).json()["detail"] == "not_on_sale"
    assert client.get(f"/v1/events/{event['id']}/ticket", headers=BUYER).json()["unavailable"] == "not_on_sale"
    stored.price_cents = 10000
    seller = db_session.get(ConnectSeller, business.id)
    seller.card_payments_status = "restricted"
    db_session.commit()
    assert _order(client, event["id"]).json()["detail"] == "not_on_sale"
    seller.card_payments_status = "active"
    db_session.commit()
    assert _order(client, event["id"], headers=SELLER).json()["detail"] == "own_event"
    assert _order(client, too_far["id"]).json()["detail"] == "not_on_sale"


def test_the_last_seat_and_the_sweeper(client, db_session, fake):
    event, _ = _sale(client, db_session, fake, member_limit=1)
    first = _order(client, event["id"])
    assert first.status_code == 200
    second = _order(client, event["id"], headers=OTHER)
    assert (second.status_code, second.json()["detail"]) == (409, "sold_out")
    order = db_session.get(Order, UUID(first.json()["order_id"]))
    order.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    assert cancel_expired_orders(db_session) == 1
    assert next(iter(fake.invoices.values()))["status"] == "void"
    assert _order(client, event["id"], headers=OTHER).status_code == 200


def test_mail_failure_retries(client, db_session, fake, monkeypatch):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"]).json()
    fake.confirm(started["client_secret"])
    paid = next(item for item in fake.events if item["type"] == "invoice.paid")

    def boom(*_args, **_kwargs):
        raise RuntimeError("mail down")

    monkeypatch.setattr("fbx_platform.ticket_orders.send_email", boom)
    payload, headers = sign(paid)
    client._transport.raise_server_exceptions = False
    assert client.post("/v1/webhooks/stripe", content=payload, headers=headers).status_code == 500
    client._transport.raise_server_exceptions = True
    assert client.get(f"/v1/orders/{started['order_id']}", headers=BUYER).json()["status"] == "paid"
    monkeypatch.setattr("fbx_platform.ticket_orders.send_email", mailer.send_email)
    retry = dict(paid)
    retry["id"] = "evt_retry"
    payload, headers = sign(retry)
    assert client.post("/v1/webhooks/stripe", content=payload, headers=headers).status_code == 200
    assert len(mailer.outbox) == 1


def test_another_user_cannot_read_the_order(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"]).json()
    _pay(client, fake, started["client_secret"])
    assert client.get(f"/v1/orders/{started['order_id']}", headers=OTHER).status_code == 404
    assert client.get(f"/v1/orders/{started['order_id']}/invoice.pdf", headers=OTHER).status_code == 404


def test_without_keys_there_is_no_ticket(client, db_session, fake, monkeypatch):
    event, _ = _sale(client, db_session, fake)
    monkeypatch.setattr(get_settings(), "stripe_secret_key", "sk_live_fake")
    assert client.get(f"/v1/events/{event['id']}/ticket", headers=BUYER).status_code == 503
    search = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=5").json()
    assert search["events"][0]["ticket"] is None


def test_an_event_with_orders_cannot_be_deleted(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    _order(client, event["id"])
    deleted = client.delete(f"/v1/events/{event['id']}", headers=SELLER)
    assert (deleted.status_code, deleted.json()["detail"]) == (409, "event_has_orders")
    db_session.get(User, "seller").role = UserRole.admin
    db_session.commit()
    bulk = client.post("/v1/events/bulk-delete", json={"ids": [event["id"]]}, headers=SELLER)
    assert bulk.status_code == 409


def test_search_shows_the_ticket(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    found = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=5").json()["events"][0]
    assert found["ticket"]["event_id"] == event["id"]
    assert found["price_cents"] == 10000
    ticket = client.get(f"/v1/events/{event['id']}/ticket", headers=BUYER).json()
    assert ticket["unavailable"] is None
    assert ticket["seller_account_id"] == "acct_seller"


def test_locale_is_stored_and_changes_only_the_mail(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    first = _order(client, event["id"], locale="de").json()
    invoices = len(fake.invoices)
    second = _order(client, event["id"], locale="fr").json()
    assert second["order_id"] == first["order_id"]
    assert len(fake.invoices) == invoices
    stored = db_session.get(Order, UUID(first["order_id"]))
    assert stored.locale == "fr"
    customer = next(c for c in fake.customers.values() if c.get("metadata", {}).get("fbx_order_id"))
    assert customer["preferred_locales"] == ["de"]


def test_a_crash_before_the_commit_reuses_the_invoice(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    first = _order(client, event["id"]).json()
    order = db_session.get(Order, UUID(first["order_id"]))
    invoice_id = order.stripe_invoice_id
    order.stripe_invoice_id = None
    order.invoice_number = None
    db_session.commit()
    second = _order(client, event["id"]).json()
    assert second["order_id"] == first["order_id"]
    assert second["client_secret"] == first["client_secret"]
    assert db_session.get(Order, UUID(first["order_id"])).stripe_invoice_id == invoice_id
    assert len(fake.invoices) == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("title", "Lake Events AG"),
        ("legal_name", "Lake Events AG"),
        ("street", "Seestrasse 2"),
        ("postal_code", "8002"),
        ("city", "Bern"),
        ("uid", "CHE-987.654.321"),
        ("vat_rate_bps", 260),
        ("business_id", "moved"),
    ],
)
def test_a_changed_seller_copy_opens_a_new_order(client, db_session, fake, field, value):
    event, business = _sale(client, db_session, fake)
    first = _order(client, event["id"]).json()
    if field == "business_id":
        other = Business(
            owner_id="seller",
            title=business.title,
            email=business.email,
            legal_name=business.legal_name,
            street=business.street,
            postal_code=business.postal_code,
            city=business.city,
            uid=business.uid,
            vat_rate_bps=business.vat_rate_bps,
        )
        db_session.add(other)
        db_session.flush()
        db_session.add(
            ConnectSeller(
                business_id=other.id,
                stripe_account_id="acct_other",
                card_payments_status="active",
                transfers_status="active",
            )
        )
        db_session.get(Event, UUID(event["id"])).business_id = other.id
    else:
        setattr(business, field, value)
    db_session.commit()
    second = _order(client, event["id"])
    assert second.status_code == 200, second.text
    assert second.json()["order_id"] != first["order_id"]
    statuses = {invoice["status"] for invoice in fake.invoices.values()}
    assert "void" in statuses and "open" in statuses


def test_a_canceled_order_is_not_invoiced(client, db_session, fake, monkeypatch):
    from fbx_platform import ticket_orders

    event, _ = _sale(client, db_session, fake)
    real = ticket_orders._reserve
    canceled_id = {}

    def reserve_then_cancel(*args, **kwargs):
        order = real(*args, **kwargs)
        if "id" not in canceled_id:
            canceled_id["id"] = order.id
            order.status = "canceled"
            db_session.commit()
        return order

    monkeypatch.setattr(ticket_orders, "_reserve", reserve_then_cancel)
    started = _order(client, event["id"])
    assert started.status_code == 200, started.text
    assert started.json()["order_id"] != str(canceled_id["id"])
    canceled = db_session.get(Order, canceled_id["id"])
    assert canceled.status == "canceled"
    assert canceled.stripe_invoice_id is None
    assert len(fake.invoices) == 1
    pending = db_session.get(Order, UUID(started.json()["order_id"]))
    assert pending.status == "pending"
    assert pending.stripe_invoice_id is not None


def test_a_second_canceled_order_is_an_error(client, db_session, fake, monkeypatch):
    from fbx_platform import ticket_orders

    event, _ = _sale(client, db_session, fake)
    real = ticket_orders._reserve

    def reserve_then_cancel(*args, **kwargs):
        order = real(*args, **kwargs)
        order.status = "canceled"
        db_session.commit()
        return order

    monkeypatch.setattr(ticket_orders, "_reserve", reserve_then_cancel)
    refused = _order(client, event["id"])
    assert (refused.status_code, refused.json()["detail"]) == (409, "not_on_sale")
    assert fake.invoices == {}
    assert all(order.stripe_invoice_id is None for order in db_session.query(Order))


def test_the_sweeper_leaves_a_paid_invoice_alone(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"]).json()
    _pay(client, fake, started["client_secret"])
    order = db_session.get(Order, UUID(started["order_id"]))
    order.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    assert cancel_expired_orders(db_session) == 0
    assert next(iter(fake.invoices.values()))["status"] == "paid"
    assert client.get(f"/v1/orders/{started['order_id']}", headers=BUYER).json()["status"] == "paid"


def test_the_unique_index_refuses_a_second_active_order(client, db_session, fake):
    from sqlalchemy.exc import IntegrityError

    event, business = _sale(client, db_session, fake)
    started = _order(client, event["id"]).json()
    first = db_session.get(Order, UUID(started["order_id"]))
    db_session.add(
        Order(
            event_id=first.event_id,
            buyer_id=first.buyer_id,
            business_id=business.id,
            status="pending",
            amount_cents=first.amount_cents,
            commission_cents=first.commission_cents,
            currency="CHF",
            locale="en",
            seller_name=first.seller_name,
            expires_at=first.expires_at,
            event_ends_at=first.event_ends_at,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_an_ended_event_is_not_on_sale(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    stored = db_session.get(Event, UUID(event["id"]))
    stored.starts_at = datetime.now(timezone.utc) - timedelta(hours=3)
    stored.ends_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()
    refused = _order(client, event["id"])
    assert (refused.status_code, refused.json()["detail"]) == (409, "not_on_sale")


def test_a_forged_paid_event_for_an_unpaid_invoice_changes_nothing(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"]).json()
    invoice_id = db_session.get(Order, UUID(started["order_id"])).stripe_invoice_id
    forged = {
        "id": "evt_unpaid",
        "type": "invoice.paid",
        "data": {
            "object": {
                "id": invoice_id,
                "metadata": {"fbx_checkout_kind": "ticket", "fbx_order_id": started["order_id"]},
            }
        },
    }
    payload, headers = sign(forged)
    assert client.post("/v1/webhooks/stripe", content=payload, headers=headers).status_code == 200
    assert client.get(f"/v1/orders/{started['order_id']}", headers=BUYER).json()["status"] == "pending"
    assert list(mailer.outbox) == []


def test_missing_webhook_secret_stops_the_card_sale(client, db_session, fake, monkeypatch):
    event, _ = _sale(client, db_session, fake)
    monkeypatch.setattr(get_settings(), "stripe_webhook_secret", "")
    page = client.get(f"/v1/events/{event['id']}/ticket", headers=BUYER).json()
    assert page["unavailable"] == "not_on_sale"
    assert _order(client, event["id"], amount=page["price_cents"]).status_code == 503
    search = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=5").json()
    assert search["events"][0]["ticket"] is None


def test_invoice_is_card_only_and_uses_the_server_amount(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    started = _order(client, event["id"], amount=10000)
    assert started.status_code == 200
    invoice = next(iter(fake.invoices.values()))
    methods = invoice["payment_settings"]["payment_method_types"]
    if isinstance(methods, dict):
        methods = list(methods.values())
    assert methods == ["card"]
    assert invoice["rendering"] == {"pdf": {"page_size": "a4"}}
    item = next(iter(fake.invoiceitems.values()))
    assert item["amount"] == 10000
    refused = _order(client, event["id"], amount=1)
    assert (refused.status_code, refused.json()["detail"]) == (409, "price_changed")


def test_closing_the_buyers_account_keeps_paid_orders_and_ends_open_ones(client, db_session, fake):
    paid_event, business = _sale(client, db_session, fake)
    start = datetime.now(timezone.utc) + timedelta(days=4)
    open_event = client.post(
        "/v1/events",
        json={
            "title": "Night run",
            "from_datetime": start.isoformat(),
            "to_datetime": (start + timedelta(hours=2)).isoformat(),
            "price_cents": 10000,
            "currency": "CHF",
            "tickets": CARD,
            "status": "published",
            **GENEVA,
        },
        headers=SELLER,
    ).json()
    paid = _order(client, paid_event["id"]).json()
    _pay(client, fake, paid["client_secret"])
    unpaid = _order(client, open_event["id"]).json()
    others = _order(client, open_event["id"], headers=OTHER).json()
    buyer = db_session.get(User, "buyer")
    preview = account_closure.preview(db_session, buyer)
    assert (preview.blocked_by, preview.tickets, preview.payments) == (None, 1, True)

    account_closure.start(db_session, buyer, "en")
    code = re.search(r"\b\d{6}\b", mailer.outbox[-1].body)[0]
    account_closure.confirm(db_session, buyer, code, "en")

    db_session.expire_all()
    assert db_session.get(Order, UUID(paid["order_id"])).status == "paid"
    assert db_session.get(Order, UUID(unpaid["order_id"])) is None
    assert db_session.get(Order, UUID(others["order_id"])).status == "pending"
    gone = db_session.get(User, "buyer")
    assert (gone.status, gone.email) == (UserStatus.deleted, None)
    statuses = {
        invoice["metadata"]["fbx_order_id"]: invoice["status"] for invoice in fake.invoices.values()
    }
    assert statuses[unpaid["order_id"]] == "void" and statuses[others["order_id"]] == "open"
    assert sorted(bool(item.get("deleted")) for item in fake.customers.values()) == [False, True, True]


def test_an_order_that_waited_for_the_account_to_close_does_not_start(client, db_session, fake):
    event, _ = _sale(client, db_session, fake)
    buyer = db_session.get(User, "buyer")
    buyer.status = UserStatus.deleted
    db_session.commit()
    with pytest.raises(HTTPException) as refused:
        start_order(db_session, ticket_client(), buyer, UUID(event["id"]), 10000, "en")
    assert refused.value.status_code == 401
    assert not fake.invoices
