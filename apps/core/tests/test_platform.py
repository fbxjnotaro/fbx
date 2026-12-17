def test_platform_checkout_stub(client, partner_headers):
    checkout = client.post(
        "/v1/platform/checkout",
        json={"kind": "partner"},
        headers=partner_headers,
    )
    assert checkout.status_code == 200
    body = checkout.json()
    assert body["session_id"]
    assert body["client_secret"]


def test_platform_subscription_not_found(client, partner_headers):
    resp = client.get("/v1/platform/subscription", headers=partner_headers)
    assert resp.status_code == 404
