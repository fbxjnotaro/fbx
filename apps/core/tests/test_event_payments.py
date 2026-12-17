import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from fbx_platform.event_rsvp_service import clear_test_rsvp_log, get_test_rsvp_log
from fbx_platform.fee_service import quote_event_ticket
from fbx_platform.firestore_events import set_test_events
from fbx_platform.models import Business, User, UserRole


def _seed_partner_business(db: Session, uid: str = "partner-test-uid") -> Business:
    user = db.get(User, uid)
    if user is None:
        user = User(id=uid, email="partner@example.com", role=UserRole.partner)
        db.add(user)
    business = Business(
        id=uuid.uuid4(),
        owner_id=uid,
        title="Gym",
        email="gym@example.com",
        is_verified=True,
        connect_onboarding_complete=True,
        stripe_connect_account_id="acct_test_123",
        event_fee_display_mode="included",
    )
    db.add(business)
    db.commit()
    db.refresh(business)
    return business


@pytest.fixture(autouse=True)
def _reset_firestore_test_state():
    set_test_events(None)
    clear_test_rsvp_log()
    yield
    set_test_events(None)
    clear_test_rsvp_log()


def test_quote_included_mode():
    quote = quote_event_ticket(
        list_price_cents=5000,
        fee_percent=8.0,
        display_mode="included",
    )
    assert quote.customer_total_cents == 5000
    assert quote.fee_cents == 400
    assert quote.partner_net_cents == 4600


def test_quote_on_top_mode():
    quote = quote_event_ticket(
        list_price_cents=5000,
        fee_percent=8.0,
        display_mode="on_top",
    )
    assert quote.fee_cents == 400
    assert quote.customer_total_cents == 5400
    assert quote.partner_net_cents == 5000


def test_event_quote_endpoint(client, partner_headers, db_session: Session):
    business = _seed_partner_business(db_session)
    future = datetime.now(timezone.utc) + timedelta(days=2)
    set_test_events(
        {
            "evt-1": {
                "ownerId": "partner-test-uid",
                "businessId": str(business.id),
                "price": 50.0,
                "memberLimt": 10,
                "confirmMembers": [],
                "from": future,
                "isPublic": True,
                "name": "Workshop",
            }
        }
    )
    res = client.get(
        "/v1/payments/event-quote",
        params={"event_id": "evt-1"},
        headers={**partner_headers, "X-Test-Uid": "buyer-uid"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["list_price_cents"] == 5000
    assert body["customer_total_cents"] == 5000
    assert body["fee_cents"] == 400


def test_event_checkout_and_confirm(client, partner_headers, db_session: Session):
    business = _seed_partner_business(db_session)
    buyer = User(id="buyer-uid", email="buyer@example.com", role=UserRole.common)
    db_session.add(buyer)
    db_session.commit()

    future = datetime.now(timezone.utc) + timedelta(days=2)
    set_test_events(
        {
            "evt-2": {
                "ownerId": "partner-test-uid",
                "businessId": str(business.id),
                "price": 25.0,
                "memberLimt": 5,
                "confirmMembers": [],
                "from": future,
                "isPublic": True,
                "name": "Class",
            }
        }
    )

    created = client.post(
        "/v1/payments/event-checkout",
        json={"event_id": "evt-2"},
        headers={**partner_headers, "X-Test-Uid": "buyer-uid"},
    )
    assert created.status_code == 201
    session_id = created.json()["session_id"]

    confirmed = client.post(
        "/v1/payments/event-checkout/confirm",
        json={"session_id": session_id, "event_id": "evt-2"},
        headers={**partner_headers, "X-Test-Uid": "buyer-uid"},
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["joined"] is True
    assert ("evt-2", "buyer-uid") in get_test_rsvp_log()


def test_patch_business_fee_display_mode(client, partner_headers, db_session: Session):
    business = _seed_partner_business(db_session)
    res = client.patch(
        f"/v1/businesses/{business.id}",
        json={"event_fee_display_mode": "on_top"},
        headers=partner_headers,
    )
    assert res.status_code == 200
    assert res.json()["event_fee_display_mode"] == "on_top"
    assert res.json()["platform_fee_percent"] == 8.0
