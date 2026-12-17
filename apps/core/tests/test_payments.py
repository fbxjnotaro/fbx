def test_payment_intent_stub(client, partner_headers):
    client.get("/v1/users/me", headers=partner_headers)
    created = client.post(
        "/v1/payments/intent",
        json={"amount": 25.0, "currency": "usd"},
        headers=partner_headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["id"]
    assert body["client_secret"]
