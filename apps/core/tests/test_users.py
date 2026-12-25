import io
import json

HEADERS = {"X-Test-Uid": "profile-test-uid", "X-Test-Email": "profile@example.com"}


def _nominatim_answers(monkeypatch, payload):
    requests = []

    def fake_urlopen(request, timeout):
        requests.append(request)
        return io.BytesIO(json.dumps(payload).encode("utf-8"))

    monkeypatch.setattr("fbx_platform.geocode._urlopen", fake_urlopen)
    return requests


def _profile(client):
    response = client.get("/v1/users/me", headers=HEADERS)
    assert response.status_code == 200
    return response.json()["profile"]


def test_address_is_geocoded_and_stored_with_coordinates(client, monkeypatch):
    requests = _nominatim_answers(monkeypatch, [{"lat": "47.2266", "lon": "8.8184"}])

    response = client.patch(
        "/v1/users/me",
        json={"location": "  Seequai 1, Rapperswil-Jona  "},
        headers=HEADERS,
    )

    assert response.status_code == 200
    assert "q=Seequai+1%2C+Rapperswil-Jona" in requests[0].full_url
    profile = response.json()["profile"]
    assert profile["location"] == "Seequai 1, Rapperswil-Jona"
    assert profile["location_latitude"] == 47.2266
    assert profile["location_longitude"] == 8.8184
    assert _profile(client) == profile


def test_address_without_coordinates_is_refused_and_nothing_is_saved(client, monkeypatch):
    _nominatim_answers(monkeypatch, [])

    response = client.patch(
        "/v1/users/me",
        json={"location": "Nowhere street 0", "interests": ["sport"]},
        headers=HEADERS,
    )

    assert response.status_code == 422
    profile = _profile(client)
    assert profile["location"] is None
    assert profile["location_latitude"] is None
    assert profile["interests"] == []


def test_address_is_refused_while_nominatim_is_unreachable(client):
    response = client.patch("/v1/users/me", json={"location": "Zürich"}, headers=HEADERS)

    assert response.status_code == 422
    assert _profile(client)["location"] is None


def test_empty_address_clears_address_and_coordinates(client, monkeypatch):
    _nominatim_answers(monkeypatch, [{"lat": "46.2044", "lon": "6.1432"}])
    client.patch("/v1/users/me", json={"location": "Geneva"}, headers=HEADERS)

    response = client.patch("/v1/users/me", json={"location": ""}, headers=HEADERS)

    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["location"] is None
    assert profile["location_latitude"] is None
    assert profile["location_longitude"] is None


def test_interests_are_stored_once_each(client):
    response = client.patch(
        "/v1/users/me",
        json={"interests": ["fitness", "free_food", "free_drink", "fitness"]},
        headers=HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["profile"]["interests"] == ["fitness", "free_food", "free_drink"]
    assert _profile(client)["interests"] == ["fitness", "free_food", "free_drink"]

    cleared = client.patch("/v1/users/me", json={"interests": []}, headers=HEADERS)
    assert cleared.json()["profile"]["interests"] == []


def test_unknown_interest_is_refused(client):
    client.patch("/v1/users/me", json={"interests": ["sport"]}, headers=HEADERS)

    response = client.patch(
        "/v1/users/me", json={"interests": ["sport", "community"]}, headers=HEADERS
    )

    assert response.status_code == 422
    assert _profile(client)["interests"] == ["sport"]
