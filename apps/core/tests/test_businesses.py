import json

from fbx_platform.models import (
    PlatformSubscription,
    PlatformSubscriptionKind,
    SubscriptionStatus,
    User,
    UserProfile,
    UserRole,
)


def _promote_partner(db_session, uid: str, email: str = "partner@example.com") -> None:
    user = db_session.get(User, uid)
    if user is None:
        user = User(id=uid, email=email, display_name="Partner User", role=UserRole.common)
        db_session.add(user)
        db_session.add(UserProfile(user_id=uid, interests=[], capabilities={}))
    user.role = UserRole.partner
    db_session.add(
        PlatformSubscription(
            user_id=uid,
            kind=PlatformSubscriptionKind.partner,
            status=SubscriptionStatus.active,
        )
    )
    db_session.commit()


def test_common_cannot_create_business(client, partner_headers, db_session):
    me = client.get("/v1/users/me", headers=partner_headers)
    assert me.status_code == 200

    created = client.post(
        "/v1/businesses",
        json={"title": "Gym A", "description": "Test", "email": "gym-a@example.com"},
        headers=partner_headers,
    )
    assert created.status_code == 403


def test_partner_business_crud_and_limit(client, partner_headers, db_session):
    _promote_partner(db_session, "partner-test-uid")

    for i in range(3):
        resp = client.post(
            "/v1/businesses",
            json={
                "title": f"Gym {i}",
                "description": "Test",
                "email": f"gym{i}@example.com",
            },
            headers=partner_headers,
        )
        assert resp.status_code == 201, resp.text

    fourth = client.post(
        "/v1/businesses",
        json={"title": "Gym 4", "description": "Test", "email": "gym4@example.com"},
        headers=partner_headers,
    )
    assert fourth.status_code == 422

    listed = client.get("/v1/businesses?mine=true", headers=partner_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 3

    business_id = listed.json()["items"][0]["id"]
    updated = client.patch(
        f"/v1/businesses/{business_id}",
        json={"title": "Updated Gym"},
        headers=partner_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated Gym"

    deleted = client.delete(f"/v1/businesses/{business_id}", headers=partner_headers)
    assert deleted.status_code == 204


def test_business_checkout_stub(client, partner_headers, db_session):
    _promote_partner(db_session, "partner-test-uid")
    created = client.post(
        "/v1/businesses",
        json={"title": "Gym", "description": "Test", "email": "checkout@example.com"},
        headers=partner_headers,
    )
    business_id = created.json()["id"]
    checkout = client.post(f"/v1/businesses/{business_id}/checkout", headers=partner_headers)
    assert checkout.status_code == 200
    assert "checkout_url" in checkout.json()


def test_webhook_activates_partner(client, partner_headers, db_session):
    me = client.get("/v1/users/me", headers=partner_headers)
    uid = me.json()["id"]
    payload = {
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "metadata": {"fbx_checkout_kind": "platform_partner", "fbx_user_id": uid},
                "subscription": "sub_test_partner",
                "customer": "cus_test_partner",
            }
        },
    }
    resp = client.post("/v1/webhooks/stripe", content=json.dumps(payload))
    assert resp.status_code == 200

    me2 = client.get("/v1/users/me", headers=partner_headers)
    assert me2.json()["role"] == "partner"
    assert me2.json()["platform_subscription"] is not None


def test_checkout_sync_from_stripe_customer(client, partner_headers, db_session, monkeypatch):
    me = client.get("/v1/users/me", headers=partner_headers)
    uid = me.json()["id"]

    from fbx_platform.models import User

    user = db_session.get(User, uid)
    user.stripe_customer_id = "cus_sync_test"
    db_session.commit()

    paid_session = {
        "id": "cs_sync_test",
        "status": "complete",
        "payment_status": "paid",
        "metadata": {"fbx_checkout_kind": "platform_partner", "fbx_user_id": uid},
        "subscription": "sub_sync_test",
        "customer": "cus_sync_test",
    }

    monkeypatch.setattr(
        "apps.fbx_api.routers.platform.list_checkout_sessions",
        lambda **_: [paid_session],
    )

    resp = client.post("/v1/platform/checkout/sync", headers=partner_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "partner"
    assert body["platform_subscription"]["status"] == "active"


def test_webhook_activates_partner_without_customer_id(client, partner_headers, db_session):
    me = client.get("/v1/users/me", headers=partner_headers)
    uid = me.json()["id"]
    payload = {
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "metadata": {"fbx_checkout_kind": "platform_partner", "fbx_user_id": uid},
                "subscription": "sub_test_partner_no_cus",
            }
        },
    }
    resp = client.post("/v1/webhooks/stripe", content=json.dumps(payload))
    assert resp.status_code == 200

    me2 = client.get("/v1/users/me", headers=partner_headers)
    assert me2.json()["role"] == "partner"
    assert me2.json()["platform_subscription"]["status"] == "active"
