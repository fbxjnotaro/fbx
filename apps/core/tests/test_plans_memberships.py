import json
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


def _setup_verified_business(db_session, owner_uid: str) -> str:
    user = db_session.get(User, owner_uid)
    if user is None:
        user = User(
            id=owner_uid,
            email="partner@example.com",
            display_name="Partner User",
            role=UserRole.common,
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
        stripe_connect_account_id="acct_stub_verified",
        connect_onboarding_complete=True,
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
    return str(business.id)


def test_plan_create_blocked_without_connect(client, partner_headers, db_session):
    business_id = _setup_verified_business(db_session, "partner-test-uid")
    business = db_session.get(Business, uuid.UUID(business_id))
    business.connect_onboarding_complete = False
    business.stripe_connect_account_id = None
    db_session.commit()

    resp = client.post(
        f"/v1/businesses/{business_id}/plans",
        json={"name": "Blocked Plan", "description": "Monthly", "amount_cents": 2500},
        headers=partner_headers,
    )
    assert resp.status_code == 402


def test_plans_crud_max_three(client, partner_headers, db_session):
    business_id = _setup_verified_business(db_session, "partner-test-uid")

    for i in range(3):
        resp = client.post(
            f"/v1/businesses/{business_id}/plans",
            json={"name": f"Plan {i}", "description": "Monthly", "amount_cents": 2500},
            headers=partner_headers,
        )
        assert resp.status_code == 201, resp.text

    fourth = client.post(
        f"/v1/businesses/{business_id}/plans",
        json={"name": "Plan 4", "description": "Monthly", "amount_cents": 2500},
        headers=partner_headers,
    )
    assert fourth.status_code == 422

    listed = client.get(f"/v1/businesses/{business_id}/plans", headers=partner_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 3


def test_join_request_flow(client, partner_headers, db_session):
    business_id = _setup_verified_business(db_session, "partner-test-uid")
    customer_headers = {
        "X-Test-Uid": "customer-test-uid",
        "X-Test-Email": "customer@example.com",
        "X-Test-Name": "Customer",
    }
    client.get("/v1/users/me", headers=customer_headers)

    created = client.post(f"/v1/businesses/{business_id}/requests", headers=customer_headers)
    assert created.status_code == 201

    pending = client.get(f"/v1/businesses/{business_id}/requests", headers=partner_headers)
    assert pending.json()["total"] == 1

    accepted = client.post(
        f"/v1/businesses/{business_id}/requests/customer-test-uid/accept",
        headers=partner_headers,
    )
    assert accepted.status_code == 200

    mine = client.get("/v1/memberships/mine", headers=customer_headers)
    assert mine.status_code == 200
    assert mine.json()["total"] == 1


def test_webhook_business_entity_verified(client, partner_headers, db_session):
    _setup_verified_business(db_session, "partner-test-uid")
    listed = client.get("/v1/businesses?mine=true", headers=partner_headers)
    business_id = listed.json()["items"][0]["id"]

    payload = {
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "metadata": {
                    "fbx_checkout_kind": "business_entity",
                    "fbx_business_id": business_id,
                },
                "subscription": "sub_test_biz",
            }
        },
    }
    resp = client.post("/v1/webhooks/stripe", content=json.dumps(payload))
    assert resp.status_code == 200

    detail = client.get(f"/v1/businesses/{business_id}", headers=partner_headers)
    assert detail.json()["is_verified"] is True
