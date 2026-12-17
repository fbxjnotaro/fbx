import uuid

from fbx_platform.models import (
    Business,
    BusinessSubscription,
    PlatformSubscription,
    PlatformSubscriptionKind,
    SubscriptionStatus,
    User,
    UserProfile,
    UserRole,
)


def test_platform_checkout_embedded_stub(client, partner_headers):
    checkout = client.post(
        "/v1/platform/checkout",
        json={"kind": "partner"},
        headers=partner_headers,
    )
    assert checkout.status_code == 200
    body = checkout.json()
    assert body["session_id"]
    assert body["client_secret"]
    assert body["client_secret"].startswith("cs_test_secret_")


def test_platform_portal_returns_410(client, partner_headers, db_session):
    user = db_session.get(User, "partner-test-uid")
    if user is None:
        user = User(
            id="partner-test-uid",
            email="partner@example.com",
            display_name="Partner User",
            role=UserRole.common,
            stripe_customer_id="cus_stub",
        )
        db_session.add(user)
        db_session.add(UserProfile(user_id="partner-test-uid", interests=[], capabilities={}))
        db_session.commit()

    resp = client.post("/v1/platform/portal", headers=partner_headers)
    assert resp.status_code == 410


def test_billing_summary_stub(client, partner_headers, db_session):
    user = db_session.get(User, "partner-test-uid")
    if user is None:
        user = User(
            id="partner-test-uid",
            email="partner@example.com",
            display_name="Partner User",
            role=UserRole.partner,
        )
        db_session.add(user)
        db_session.add(UserProfile(user_id="partner-test-uid", interests=[], capabilities={}))
    user.role = UserRole.partner
    db_session.add(
        PlatformSubscription(
            user_id="partner-test-uid",
            kind=PlatformSubscriptionKind.partner,
            status=SubscriptionStatus.active,
        )
    )
    business = Business(
        owner_id="partner-test-uid",
        title="Gym",
        description="",
        email="gym@example.com",
        is_verified=True,
    )
    db_session.add(business)
    db_session.flush()
    db_session.add(
        BusinessSubscription(
            business_id=business.id,
            status=SubscriptionStatus.active,
        )
    )
    db_session.commit()

    resp = client.get("/v1/billing/summary", headers=partner_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["platform_subscription"]["kind"] == "platform_partner"
    assert len(body["business_subscriptions"]) >= 1


def test_business_checkout_confirm_stub(client, partner_headers, db_session):
    user = db_session.get(User, "partner-test-uid")
    if user is None:
        user = User(
            id="partner-test-uid",
            email="partner@example.com",
            display_name="Partner User",
            role=UserRole.partner,
        )
        db_session.add(user)
        db_session.add(UserProfile(user_id="partner-test-uid", interests=[], capabilities={}))
    user.role = UserRole.partner
    db_session.add(
        PlatformSubscription(
            user_id="partner-test-uid",
            kind=PlatformSubscriptionKind.partner,
            status=SubscriptionStatus.active,
        )
    )
    business = Business(
        owner_id="partner-test-uid",
        title="Confirm Biz",
        description="",
        email="confirm@example.com",
        is_verified=False,
    )
    db_session.add(business)
    db_session.commit()
    business_id = str(business.id)

    checkout = client.post(f"/v1/businesses/{business_id}/checkout", headers=partner_headers)
    assert checkout.status_code == 200
    session_id = checkout.json()["session_id"]

    confirm = client.post(
        f"/v1/businesses/{business_id}/checkout/confirm",
        json={"session_id": session_id},
        headers=partner_headers,
    )
    assert confirm.status_code == 200
    assert confirm.json()["is_verified"] is True


def test_members_enriched_fields(client, partner_headers, db_session):
    user = db_session.get(User, "partner-test-uid")
    if user is None:
        user = User(
            id="partner-test-uid",
            email="partner@example.com",
            display_name="Partner User",
            role=UserRole.partner,
        )
        db_session.add(user)
        db_session.add(UserProfile(user_id="partner-test-uid", interests=[], capabilities={}))
    user.role = UserRole.partner
    business = Business(
        owner_id="partner-test-uid",
        title="Member Gym",
        description="",
        email="member@example.com",
        is_verified=True,
    )
    db_session.add(business)
    db_session.flush()

    invite = client.post(
        f"/v1/businesses/{business.id}/members",
        json={"external_email": "customer@example.com"},
        headers=partner_headers,
    )
    assert invite.status_code == 201
    body = invite.json()
    assert body["business_title"] == "Member Gym"
    assert body["external_email"] == "customer@example.com"

    listing = client.get(f"/v1/businesses/{business.id}/members", headers=partner_headers)
    assert listing.status_code == 200
    items = listing.json()["items"]
    assert items[0]["business_title"] == "Member Gym"
