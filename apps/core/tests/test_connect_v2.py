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


def _setup_verified_business(db_session, owner_uid: str) -> Business:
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


def test_connect_onboard_returns_url(client, partner_headers, db_session):
    business = _setup_verified_business(db_session, "partner-test-uid")

    resp = client.post(
        f"/v1/businesses/{business.id}/connect/onboard",
        headers=partner_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "url" in body
    assert body["url"]

    status = client.get(
        f"/v1/businesses/{business.id}/connect/status",
        headers=partner_headers,
    )
    assert status.json()["account_id"] is not None


def test_connect_status_stub_not_ready(client, partner_headers, db_session):
    business = _setup_verified_business(db_session, "partner-test-uid")
    business.stripe_connect_account_id = f"acct_stub_{business.id}"
    db_session.commit()

    resp = client.get(
        f"/v1/businesses/{business.id}/connect/status",
        headers=partner_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["account_id"] == f"acct_stub_{business.id}"
    assert body["onboarding_complete"] is False
    assert body["charges_enabled"] is False


def test_webhook_v2_account_updated_marks_connect_complete(client, partner_headers, db_session):
    business = _setup_verified_business(db_session, "partner-test-uid")
    account_id = f"acct_stub_{business.id}"
    business.stripe_connect_account_id = account_id
    db_session.commit()

    payload = {
        "type": "v2.core.account.updated",
        "data": {
            "object": {
                "id": account_id,
                "metadata": {"fbx_business_id": str(business.id)},
                "configuration": {
                    "merchant": {
                        "capabilities": {
                            "card_payments": {"status": "active"},
                        },
                    },
                },
                "requirements": {
                    "summary": {
                        "minimum_deadline": {"status": "eventually_due"},
                    },
                },
            }
        },
    }
    resp = client.post("/v1/webhooks/stripe", content=json.dumps(payload))
    assert resp.status_code == 200

    status = client.get(
        f"/v1/businesses/{business.id}/connect/status",
        headers=partner_headers,
    )
    assert status.json()["onboarding_complete"] is True

    detail = client.get(f"/v1/businesses/{business.id}", headers=partner_headers)
    assert detail.json()["connect_onboarding_complete"] is True
