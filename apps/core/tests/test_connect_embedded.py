import json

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


def _verified_business(db_session, owner_uid: str = "partner-test-uid") -> Business:
    user = db_session.get(User, owner_uid)
    if user is None:
        user = User(
            id=owner_uid,
            email="partner@example.com",
            display_name="Partner User",
            role=UserRole.partner,
        )
        db_session.add(user)
        db_session.add(UserProfile(user_id=owner_uid, interests=[], capabilities={}))
    user.role = UserRole.partner
    db_session.add(
        PlatformSubscription(
            user_id=owner_uid,
            kind=PlatformSubscriptionKind.partner,
            status=SubscriptionStatus.active,
        )
    )
    business = Business(
        owner_id=owner_uid,
        title="Verified Gym",
        description="",
        email="verified@example.com",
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
    db_session.refresh(business)
    return business


def test_connect_init_blocked_before_verified(client, partner_headers, db_session):
    user = db_session.get(User, "partner-test-uid")
    if user is None:
        user = User(
            id="partner-test-uid",
            email="partner@example.com",
            display_name="Partner",
            role=UserRole.partner,
        )
        db_session.add(user)
        db_session.add(UserProfile(user_id="partner-test-uid", interests=[], capabilities={}))
    business = Business(
        owner_id="partner-test-uid",
        title="Draft",
        description="",
        email="draft@example.com",
        is_verified=False,
    )
    db_session.add(business)
    db_session.commit()

    resp = client.post(
        f"/v1/businesses/{business.id}/connect/init",
        json={"country": "US", "entity_type": "individual"},
        headers=partner_headers,
    )
    assert resp.status_code == 402


def test_connect_init_after_verified(client, partner_headers, db_session):
    business = _verified_business(db_session)

    resp = client.post(
        f"/v1/businesses/{business.id}/connect/init",
        json={"country": "US", "entity_type": "individual"},
        headers=partner_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["account_id"].startswith("acct_stub_")
    assert body["country"] == "US"
    assert body["entity_type"] == "individual"
    assert body["onboarding_mode"] == "embedded"
    assert "fields" in body


def test_connect_requirements_after_init(client, partner_headers, db_session):
    business = _verified_business(db_session)
    client.post(
        f"/v1/businesses/{business.id}/connect/init",
        json={"country": "DE", "entity_type": "company"},
        headers=partner_headers,
    )

    resp = client.get(
        f"/v1/businesses/{business.id}/connect/requirements",
        headers=partner_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "requirements_due" in body
    assert "fields" in body


def test_connect_config(client, partner_headers, db_session):
    business = _verified_business(db_session)
    resp = client.get(
        f"/v1/businesses/{business.id}/connect/config",
        headers=partner_headers,
    )
    assert resp.status_code == 200
    assert "stripe_api_version" in resp.json()


def test_connect_accept_tos(client, partner_headers, db_session):
    business = _verified_business(db_session)
    client.post(
        f"/v1/businesses/{business.id}/connect/init",
        json={"country": "US", "entity_type": "individual"},
        headers=partner_headers,
    )
    resp = client.post(
        f"/v1/businesses/{business.id}/connect/accept-tos",
        json={},
        headers=partner_headers,
    )
    assert resp.status_code == 200


def test_connect_bank_complete_stub(client, partner_headers, db_session):
    business = _verified_business(db_session)
    client.post(
        f"/v1/businesses/{business.id}/connect/init",
        json={"country": "US", "entity_type": "individual"},
        headers=partner_headers,
    )
    resp = client.post(
        f"/v1/businesses/{business.id}/connect/bank-complete",
        json={"financial_connections_account_id": "fca_stub_test"},
        headers=partner_headers,
    )
    assert resp.status_code == 200


def test_connect_submit_stub(client, partner_headers, db_session):
    business = _verified_business(db_session)
    client.post(
        f"/v1/businesses/{business.id}/connect/init",
        json={"country": "US", "entity_type": "individual"},
        headers=partner_headers,
    )

    resp = client.post(
        f"/v1/businesses/{business.id}/connect/submit",
        headers=partner_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["onboarding_complete"] is True


def test_plan_blocked_until_connect_submit(client, partner_headers, db_session):
    business = _verified_business(db_session)

    blocked = client.post(
        f"/v1/businesses/{business.id}/plans",
        json={"name": "Plan A", "description": "Monthly", "amount_cents": 2500},
        headers=partner_headers,
    )
    assert blocked.status_code == 402

    client.post(
        f"/v1/businesses/{business.id}/connect/init",
        json={"country": "US", "entity_type": "individual"},
        headers=partner_headers,
    )
    client.post(f"/v1/businesses/{business.id}/connect/submit", headers=partner_headers)

    ok = client.post(
        f"/v1/businesses/{business.id}/plans",
        json={"name": "Plan A", "description": "Monthly", "amount_cents": 2500},
        headers=partner_headers,
    )
    assert ok.status_code == 201, ok.text


def test_hosted_fallback_disabled(client, partner_headers, db_session):
    business = _verified_business(db_session)
    resp = client.post(
        f"/v1/businesses/{business.id}/connect/hosted-fallback",
        headers=partner_headers,
    )
    assert resp.status_code == 410


def test_dashboard_link_disabled(client, partner_headers, db_session):
    business = _verified_business(db_session)
    business.stripe_connect_account_id = "acct_stub_test"
    db_session.commit()
    resp = client.get(
        f"/v1/businesses/{business.id}/connect/dashboard-link",
        headers=partner_headers,
    )
    assert resp.status_code == 410
