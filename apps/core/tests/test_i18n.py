def test_list_languages(client):
    response = client.get("/v1/i18n/languages")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 5
    codes = {item["code"] for item in data}
    assert codes == {"en", "de", "fr", "it", "es"}
    en = next(item for item in data if item["code"] == "en")
    assert en["name"] == "English"


def test_preferred_locale_patch(client):
    headers = {
        "X-Test-Uid": "locale-test-uid",
        "X-Test-Email": "locale@example.com",
    }
    client.get("/v1/users/me", headers=headers)

    updated = client.patch(
        "/v1/users/me",
        json={"preferred_locale": "de"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["preferred_locale"] == "de"

    me = client.get("/v1/users/me", headers=headers)
    assert me.json()["preferred_locale"] == "de"


def test_preferred_locale_invalid(client):
    headers = {
        "X-Test-Uid": "locale-invalid-uid",
        "X-Test-Email": "invalid@example.com",
    }
    client.get("/v1/users/me", headers=headers)

    response = client.patch(
        "/v1/users/me",
        json={"preferred_locale": "xx"},
        headers=headers,
    )
    assert response.status_code == 422
