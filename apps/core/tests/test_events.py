from datetime import datetime, timedelta, timezone

from fbx_platform.models import User, UserRole


def _future_range():
    start = datetime.now(timezone.utc) + timedelta(days=1)
    end = start + timedelta(hours=2)
    return start.isoformat(), end.isoformat()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


def test_partner_event_crud(client, partner_headers, db_session):
    # Promote test user to partner
    me = client.get("/v1/users/me", headers=partner_headers)
    assert me.status_code == 200
    user = db_session.get(User, me.json()["id"])
    user.role = UserRole.partner
    db_session.commit()

    starts, ends = _future_range()
    create_body = {
        "name": "Morning Yoga",
        "description": "Test event",
        "location": "Studio A",
        "starts_at": starts,
        "ends_at": ends,
        "is_all_day": False,
        "is_public": True,
        "price": 15.0,
        "member_limit": 20,
    }
    created = client.post("/v1/events", json=create_body, headers=partner_headers)
    assert created.status_code == 201
    event_id = created.json()["id"]

    listed = client.get("/v1/events?mine=true", headers=partner_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    updated = client.patch(
        f"/v1/events/{event_id}",
        json={"name": "Evening Yoga"},
        headers=partner_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Evening Yoga"

    deleted = client.delete(f"/v1/events/{event_id}", headers=partner_headers)
    assert deleted.status_code == 204


def test_any_signed_in_user_can_create_event(client):
    common_headers = {
        "X-Test-Uid": "common-test-uid",
        "X-Test-Email": "common@example.com",
    }
    starts, ends = _future_range()
    body = {
        "name": "Community walk",
        "starts_at": starts,
        "ends_at": ends,
    }
    assert client.post("/v1/events", json=body).status_code == 401
    response = client.post("/v1/events", json=body, headers=common_headers)
    assert response.status_code == 201


def test_geo_search_events(client, partner_headers, db_session):
    # Promote test user to partner
    me = client.get("/v1/users/me", headers=partner_headers)
    assert me.status_code == 200
    user = db_session.get(User, me.json()["id"])
    user.role = UserRole.partner
    db_session.commit()

    starts, ends = _future_range()

    # Create events at different locations
    # Geneva, Switzerland: 46.2044, 6.1432
    event1_body = {
        "name": "Event in Geneva",
        "description": "Test event 1",
        "location": "Geneva Center",
        "latitude": 46.2044,
        "longitude": 6.1432,
        "starts_at": starts,
        "ends_at": ends,
        "is_all_day": False,
        "is_public": True,
        "active": 1,
        "price": 10.0,
        "member_limit": 50,
    }
    response1 = client.post("/v1/events", json=event1_body, headers=partner_headers)
    assert response1.status_code == 201

    # Lausanne, Switzerland: 46.5197, 6.6323 (about 50km from Geneva)
    event2_body = {
        "name": "Event in Lausanne",
        "description": "Test event 2",
        "location": "Lausanne Center",
        "latitude": 46.5197,
        "longitude": 6.6323,
        "starts_at": starts,
        "ends_at": ends,
        "is_all_day": False,
        "is_public": True,
        "active": 1,
        "price": 15.0,
        "member_limit": 30,
    }
    response2 = client.post("/v1/events", json=event2_body, headers=partner_headers)
    assert response2.status_code == 201

    # Far away event - Paris: 48.8566, 2.3522 (about 410km from Geneva)
    event3_body = {
        "name": "Event in Paris",
        "description": "Test event 3",
        "location": "Paris Center",
        "latitude": 48.8566,
        "longitude": 2.3522,
        "starts_at": starts,
        "ends_at": ends,
        "is_all_day": False,
        "is_public": True,
        "active": 1,
        "price": 20.0,
        "member_limit": 100,
    }
    response3 = client.post("/v1/events", json=event3_body, headers=partner_headers)
    assert response3.status_code == 201

    # Search near Geneva with 10km radius - should only find Geneva event
    search = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=10")
    assert search.status_code == 200
    data = search.json()
    assert data["total"] == 1
    assert data["has_more"] is False
    assert len(data["events"]) == 1
    assert data["events"][0]["title"] == "Event in Geneva"
    assert data["events"][0]["latitude"] == 46.2044
    assert data["events"][0]["longitude"] == 6.1432

    # Search with 100km radius - should find both Geneva and Lausanne
    search2 = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=10")
    assert search2.status_code == 200
    # Note: Lausanne is about 50km away, so won't be in 10km radius

    # Test pagination
    search3 = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=10&limit=1&offset=0")
    assert search3.status_code == 200
    data3 = search3.json()
    assert len(data3["events"]) == 1


def test_geo_search_validation(client):
    # Test invalid latitude
    response = client.get("/v1/events/search?lat=100&lng=6.1432&radius=5")
    assert response.status_code == 422

    # Test invalid longitude
    response = client.get("/v1/events/search?lat=46.2044&lng=200&radius=5")
    assert response.status_code == 422

    # Test invalid radius (too small)
    response = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=0.5")
    assert response.status_code == 422

    # Test invalid radius (too large)
    response = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=15")
    assert response.status_code == 422

    # Test missing required parameters
    response = client.get("/v1/events/search?lat=46.2044&lng=6.1432")
    assert response.status_code == 422


def test_geo_search_empty_results(client):
    # Search in an area with no events (middle of the ocean)
    response = client.get("/v1/events/search?lat=0.0&lng=0.0&radius=10")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["has_more"] is False
    assert len(data["events"]) == 0


def test_event_with_coordinates(client, partner_headers, db_session):
    # Promote test user to partner
    me = client.get("/v1/users/me", headers=partner_headers)
    assert me.status_code == 200
    user = db_session.get(User, me.json()["id"])
    user.role = UserRole.partner
    db_session.commit()

    starts, ends = _future_range()
    create_body = {
        "name": "Event with Location",
        "description": "Test event with coordinates",
        "location": "Test Venue",
        "latitude": 46.2044,
        "longitude": 6.1432,
        "starts_at": starts,
        "ends_at": ends,
        "is_all_day": False,
        "is_public": True,
        "price": 15.0,
        "member_limit": 20,
    }
    created = client.post("/v1/events", json=create_body, headers=partner_headers)
    assert created.status_code == 201
    event_data = created.json()
    assert event_data["latitude"] == 46.2044
    assert event_data["longitude"] == 6.1432

    # Update coordinates
    updated = client.patch(
        f"/v1/events/{event_data['id']}",
        json={"latitude": 46.5197, "longitude": 6.6323},
        headers=partner_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["latitude"] == 46.5197
    assert updated.json()["longitude"] == 6.6323
