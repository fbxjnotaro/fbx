import uuid

from sqlalchemy.orm import Session

from fbx_platform.fee_service import quote_event_ticket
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
