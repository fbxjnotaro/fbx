from datetime import datetime, timedelta, timezone
from uuid import UUID

from fbx_platform.models import Event, EventSource, User, UserRole

OTHER = {"X-Test-Uid": "other-admin-uid", "X-Test-Email": "other-admin@example.com"}
ADMIN = {"X-Test-Uid": "ceo-admin-uid", "X-Test-Email": "ceo@example.com"}
COMMON = {"X-Test-Uid": "common-admin-uid", "X-Test-Email": "member@example.com"}


def _range():
    start = datetime.now(timezone.utc) + timedelta(days=2)
    end = start + timedelta(hours=2)
    return start.isoformat(), end.isoformat()


def _promote_admin(client, db_session, headers):
    me = client.get("/v1/users/me", headers=headers)
    assert me.status_code == 200
    user = db_session.get(User, me.json()["id"])
    user.role = UserRole.admin
    db_session.commit()
    return user


def _create(client, headers, title, **extra):
    starts, ends = _range()
    body = {
        "title": title,
        "from_datetime": starts,
        "to_datetime": ends,
        "timezone": "UTC",
        "latitude": 46.2,
        "longitude": 6.1,
        "location": "Geneva",
        "active": 1,
        "is_public": True,
        **extra,
    }
    response = client.post("/v1/events", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_non_admin_cannot_use_admin_routes(client):
    assert client.get("/v1/admin/events", headers=COMMON).status_code == 403
    assert client.get("/v1/admin/users", headers=COMMON).status_code == 403
    assert client.get("/v1/events?all=true", headers=COMMON).status_code == 403
    assert client.post("/v1/events/bulk-delete", json={"ids": ["00000000-0000-0000-0000-000000000001"]}, headers=COMMON).status_code == 403


def test_admin_lists_and_edits_another_owners_event(client, db_session):
    created = _create(client, OTHER, "Owner draft", active=0, is_public=False)
    _promote_admin(client, db_session, ADMIN)

    listed = client.get("/v1/admin/events", headers=ADMIN)
    assert listed.status_code == 200
    ids = {row["id"] for row in listed.json()}
    assert created["id"] in ids
    row = next(item for item in listed.json() if item["id"] == created["id"])
    assert row["owner_email"] == "other-admin@example.com"
    assert row["source"] == "user"

    patched = client.patch(
        f"/v1/events/{created['id']}",
        json={"title": "Admin edit"},
        headers=ADMIN,
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Admin edit"

    deleted = client.delete(f"/v1/events/{created['id']}", headers=ADMIN)
    assert deleted.status_code == 204
    assert client.get(f"/v1/events/{created['id']}", headers=ADMIN).status_code == 404


def test_admin_source_filter_separates_imported_rows(client, db_session):
    user_event = _create(client, OTHER, "User created")
    imported = _create(client, OTHER, "Crawler row")
    event = db_session.get(Event, UUID(imported["id"]))
    event.source = EventSource.imported
    db_session.commit()
    _promote_admin(client, db_session, ADMIN)

    users = client.get("/v1/admin/events?source=user", headers=ADMIN).json()
    crawler = client.get("/v1/admin/events?source=imported", headers=ADMIN).json()
    assert {row["id"] for row in users} == {user_event["id"]}
    assert {row["id"] for row in crawler} == {imported["id"]}
    assert crawler[0]["source"] == "imported"


def test_admin_bulk_delete_selected_events(client, db_session):
    first = _create(client, OTHER, "Keep me")
    second = _create(client, OTHER, "Remove one")
    third = _create(client, OTHER, "Remove two")
    _promote_admin(client, db_session, ADMIN)

    response = client.post(
        "/v1/events/bulk-delete",
        json={"ids": [second["id"], third["id"]]},
        headers=ADMIN,
    )
    assert response.status_code == 200
    assert response.json()["deleted"] == 2
    remaining = {row["id"] for row in client.get("/v1/admin/events", headers=ADMIN).json()}
    assert first["id"] in remaining
    assert second["id"] not in remaining
    assert third["id"] not in remaining


def test_organizer_still_cannot_edit_another_owners_event(client):
    created = _create(client, OTHER, "Still private", active=0, is_public=False)
    assert client.patch(f"/v1/events/{created['id']}", json={"title": "Nope"}, headers=COMMON).status_code == 403
    assert client.delete(f"/v1/events/{created['id']}", headers=COMMON).status_code == 403
