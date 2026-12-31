import csv
import io
from datetime import datetime, timedelta, timezone

from openpyxl import Workbook

from fbx_platform.event_expiry import archive_ended_published_events, event_has_ended, event_when
from fbx_platform.event_files import EVENT_COLUMNS
from fbx_platform.models import Event, EventStatus, User, UserRole

OTHER_HEADERS = {"X-Test-Uid": "other-test-uid", "X-Test-Email": "other@example.com"}
GENEVA = {"latitude": 46.2044, "longitude": 6.1432}


def _future_range():
    start = datetime.now(timezone.utc) + timedelta(days=1)
    end = start + timedelta(hours=2)
    return start.isoformat(), end.isoformat()


def _past_range():
    end = datetime.now(timezone.utc) - timedelta(hours=1)
    start = end - timedelta(hours=2)
    return start.isoformat(), end.isoformat()


def _ongoing_range():
    now = datetime.now(timezone.utc)
    return (now - timedelta(hours=1)).isoformat(), (now + timedelta(hours=1)).isoformat()


def _template_row(**overrides):
    return {
        "title": "Sunset run",
        "from_datetime": "2027-06-05T19:00",
        "to_datetime": "2027-06-05T20:00",
        "timezone": "Europe/Zurich",
        **GENEVA,
        **overrides,
    }


def _search_titles(client):
    response = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=5")
    assert response.status_code == 200
    return [event["title"] for event in response.json()["events"]]


def _errors(response):
    return {(error["row"], error["field"]) for error in response.json()["errors"]}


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

    nearby_body = {
        "name": "Event 16km from Geneva",
        "description": "Inside 50 km, outside 10 km",
        "location": "Nyon",
        "latitude": 46.3480,
        "longitude": 6.1432,
        "starts_at": starts,
        "ends_at": ends,
        "is_all_day": False,
        "is_public": True,
        "active": 1,
        "price": 12.0,
        "member_limit": 40,
    }
    nearby = client.post("/v1/events", json=nearby_body, headers=partner_headers)
    assert nearby.status_code == 201

    search10 = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=10")
    assert search10.status_code == 200
    assert {event["title"] for event in search10.json()["events"]} == {"Event in Geneva"}

    search50 = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=50")
    assert search50.status_code == 200
    data50 = search50.json()
    assert {event["title"] for event in data50["events"]} == {
        "Event in Geneva",
        "Event 16km from Geneva",
    }
    assert data50["events"][0]["title"] == "Event in Geneva"

    # Lausanne is about 51 km from Geneva, so it needs the 100 km radius.
    search100 = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=100")
    assert search100.status_code == 200
    assert {event["title"] for event in search100.json()["events"]} == {
        "Event in Geneva",
        "Event 16km from Geneva",
        "Event in Lausanne",
    }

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
    response = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=101")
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


def test_event_fields_round_trip(client, partner_headers):
    body = _template_row(
        external_id="run-1",
        source_locale="de",
        title="Abendlauf",
        description="Locker am See",
        location="Quai",
        price_cents=1500,
        currency="eur",
        member_limit=12,
        kind="sport",
        tags="Running; outdoor;running",
        free_food=True,
        source_name="Club",
        source_url="https://club.example/run",
        organizer_email="host@club.example",
        commission_bps=300,
        recurrence_rule="FREQ=WEEKLY;BYDAY=WE",
        active=1,
    )
    created = client.post("/v1/events", json=body, headers=partner_headers)
    assert created.status_code == 201
    event_id = created.json()["id"]

    got = client.get(f"/v1/events/{event_id}", headers=partner_headers).json()
    assert {key: got[key] for key in (
        "external_id", "source_locale", "name", "description", "location", "timezone",
        "price_cents", "price", "currency", "member_limit", "kind", "tags", "free_entry",
        "free_food", "free_drink", "source", "source_name", "source_url", "organizer_email",
        "commission_bps", "recurrence_rule", "status", "active", "listing_credits_spent",
    )} == {
        "external_id": "run-1",
        "source_locale": "de",
        "name": "Abendlauf",
        "description": "Locker am See",
        "location": "Quai",
        "timezone": "Europe/Zurich",
        "price_cents": 1500,
        "price": 15.0,
        "currency": "EUR",
        "member_limit": 12,
        "kind": "sport",
        "tags": ["running", "outdoor"],
        "free_entry": False,
        "free_food": True,
        "free_drink": False,
        "source": "user",
        "source_name": "Club",
        "source_url": "https://club.example/run",
        "organizer_email": "host@club.example",
        "commission_bps": 300,
        "recurrence_rule": "FREQ=WEEKLY;BYDAY=WE",
        "status": "published",
        "active": True,
        "listing_credits_spent": 0,
    }
    assert datetime.fromisoformat(got["starts_at"]).replace(tzinfo=timezone.utc) == datetime(
        2027, 6, 5, 17, 0, tzinfo=timezone.utc
    )
    assert got["translations"] == {
        "de": {"title": "Abendlauf", "description": "Locker am See", "translation_status": "source"}
    }

    patched = client.patch(
        f"/v1/events/{event_id}",
        json={"source_locale": "en", "title": "Evening run"},
        headers=partner_headers,
    ).json()
    assert patched["name"] == "Evening run"
    assert patched["price_cents"] == 1500
    assert patched["starts_at"] == got["starts_at"]
    assert patched["translations"] == {
        "de": {"title": "Abendlauf", "description": "Locker am See", "translation_status": "human"},
        "en": {"title": "Evening run", "description": "Locker am See", "translation_status": "source"},
    }


def test_legacy_price_syncs_cents_and_free_entry(client, partner_headers):
    paid = client.post("/v1/events", json=_template_row(price=12.5), headers=partner_headers).json()
    assert (paid["price_cents"], paid["price"], paid["free_entry"]) == (1250, 12.5, False)

    free = client.post("/v1/events", json=_template_row(price=0), headers=partner_headers).json()
    assert (free["price_cents"], free["free_entry"], free["status"]) == (0, True, "draft")


def test_missing_price_is_unknown_not_free(client, partner_headers):
    unknown = client.post("/v1/events", json=_template_row(), headers=partner_headers).json()
    assert (unknown["price_cents"], unknown["price"], unknown["free_entry"]) == (None, None, False)

    stated = client.post(
        "/v1/events", json=_template_row(free_entry=True), headers=partner_headers
    ).json()
    assert (stated["price_cents"], stated["free_entry"]) == (0, True)

    url = f"/v1/events/{unknown['id']}"
    renamed = client.patch(url, json={"title": "Renamed"}, headers=partner_headers).json()
    assert (renamed["price_cents"], renamed["free_entry"]) == (None, False)


def test_patch_can_set_and_clear_the_price(client, partner_headers):
    event = client.post("/v1/events", json=_template_row(price=0), headers=partner_headers).json()
    url = f"/v1/events/{event['id']}"
    for cleared in ({"price_cents": None}, {"price": None}):
        body = client.patch(url, json=cleared, headers=partner_headers).json()
        assert (body["price_cents"], body["price"], body["free_entry"]) == (None, None, False)
        body = client.patch(url, json={"free_entry": True}, headers=partner_headers).json()
        assert (body["price_cents"], body["free_entry"]) == (0, True)


def test_search_returns_price_and_source(client, partner_headers):
    rows = [
        _template_row(title="Paid", active=1, price_cents=1550, currency="EUR",
                      source_name="Club", source_url="https://club.example/run"),
        _template_row(title="Free", active=1, price_cents=0),
        _template_row(title="Unknown", active=1),
    ]
    created = client.post("/v1/events/bulk", json={"events": rows}, headers=partner_headers)
    assert created.status_code == 200
    url = "/v1/events/search?lat=46.2044&lng=6.1432&radius=5"
    found = {event["title"]: event for event in client.get(url).json()["events"]}
    assert {
        title: (event["price_cents"], event["currency"], "free_entry" in event["tags"])
        for title, event in found.items()
    } == {"Paid": (1550, "EUR", False), "Free": (0, "CHF", True), "Unknown": (None, "CHF", False)}
    assert (found["Paid"]["source_name"], found["Paid"]["source_url"]) == (
        "Club",
        "https://club.example/run",
    )
    assert found["Unknown"]["source_url"] is None
    only_free = client.get(f"{url}&tags=free_entry").json()["events"]
    assert [event["title"] for event in only_free] == ["Free"]


def test_invalid_event_returns_field_errors(client, partner_headers):
    response = client.post(
        "/v1/events",
        json=_template_row(
            to_datetime="2027-06-05T18:00",
            timezone="Mars/Olympus",
            kind="party",
            price_cents=500,
            free_entry=True,
            latitude=None,
            longitude=None,
            active=1,
        ),
        headers=partner_headers,
    )
    assert response.status_code == 422
    assert _errors(response) == {
        (None, "timezone"),
        (None, "to_datetime"),
        (None, "kind"),
        (None, "free_entry"),
        (None, "latitude"),
        (None, "longitude"),
    }


def test_only_published_public_events_reach_search(client, partner_headers):
    published = client.post(
        "/v1/events", json=_template_row(title="Published", active=1), headers=partner_headers
    ).json()
    draft = client.post(
        "/v1/events", json=_template_row(title="Draft", active=0), headers=partner_headers
    ).json()
    client.post(
        "/v1/events",
        json=_template_row(title="Private", active=1, is_public=False),
        headers=partner_headers,
    )
    assert _search_titles(client) == ["Published"]

    client.patch(f"/v1/events/{draft['id']}", json={"active": 1}, headers=partner_headers)
    client.patch(f"/v1/events/{published['id']}", json={"active": 0}, headers=partner_headers)
    assert _search_titles(client) == ["Draft"]

    listed = client.get("/v1/events", headers=OTHER_HEADERS).json()
    assert [event["name"] for event in listed] == ["Draft"]
    assert client.get(f"/v1/events/{published['id']}", headers=OTHER_HEADERS).status_code == 403


def test_search_tags_carry_kind_and_perks(client, partner_headers):
    client.post(
        "/v1/events",
        json=_template_row(active=1, price=0, kind="wellness", free_drink=True, tags="yoga"),
        headers=partner_headers,
    )
    url = "/v1/events/search?lat=46.2044&lng=6.1432&radius=5"
    tags = client.get(url, headers=partner_headers).json()["events"][0]["tags"]
    assert tags == ["wellness", "free_entry", "free_drink", "yoga"]


def test_search_tags_keep_events_with_any_of_them(client, partner_headers):
    for title, extra in [
        ("Crossfit", {"kind": "fitness"}),
        ("Football", {"kind": "sport"}),
        ("Soup kitchen", {"kind": "community", "free_food": True}),
        ("Choir", {"kind": "community"}),
    ]:
        created = client.post(
            "/v1/events", json=_template_row(title=title, active=1, **extra), headers=partner_headers
        )
        assert created.status_code == 201, created.json()

    def titles(tags: str) -> tuple[list[str], int]:
        url = f"/v1/events/search?lat=46.2044&lng=6.1432&radius=5&tags={tags}"
        body = client.get(url, headers=partner_headers).json()
        return sorted(event["title"] for event in body["events"]), body["total"]

    assert titles("fitness") == (["Crossfit"], 1)
    assert titles("sport,%20free_food") == (["Football", "Soup kitchen"], 2)
    assert titles("FITNESS,free_drink") == (["Crossfit"], 1)
    assert titles("") == (["Choir", "Crossfit", "Football", "Soup kitchen"], 4)
    assert sorted(_search_titles(client)) == ["Choir", "Crossfit", "Football", "Soup kitchen"]


def test_only_owner_can_change_event(client, partner_headers):
    event = client.post("/v1/events", json=_template_row(active=1), headers=partner_headers).json()
    url = f"/v1/events/{event['id']}"
    assert client.patch(url, json={"title": "Taken"}, headers=OTHER_HEADERS).status_code == 403
    assert client.delete(url, headers=OTHER_HEADERS).status_code == 403
    assert client.delete(url, headers=partner_headers).status_code == 204
    assert client.get(url, headers=partner_headers).status_code == 404


def test_bulk_json_rejects_whole_batch_on_any_row_error(client, partner_headers):
    batch = {"events": [_template_row(title="Good"), _template_row(title=""), _template_row(title="Also good", kind="x")]}

    preview = client.post("/v1/events/bulk?dry_run=true", json=batch, headers=partner_headers)
    assert preview.status_code == 200
    assert [row["row"] for row in preview.json()["rows"]] == [1]
    assert _errors(preview) == {(2, "title"), (3, "kind")}

    committed = client.post("/v1/events/bulk", json=batch, headers=partner_headers)
    assert committed.status_code == 422
    assert committed.json()["created"] == []
    assert client.get("/v1/events?mine=true", headers=partner_headers).json() == []


def test_bulk_external_id_is_idempotent_per_owner(client, partner_headers):
    batch = {"events": [_template_row(external_id="a", active=1), _template_row(external_id="b")]}
    first = client.post("/v1/events/bulk", json=batch, headers=partner_headers).json()
    assert (len(first["created"]), len(first["updated"])) == (2, 0)

    batch["events"][0]["title"] = "Renamed"
    second = client.post("/v1/events/bulk", json=batch, headers=partner_headers).json()
    assert (len(second["created"]), len(second["updated"])) == (0, 2)
    mine = client.get("/v1/events?mine=true", headers=partner_headers).json()
    assert sorted(event["name"] for event in mine) == ["Renamed", "Sunset run"]

    other = client.post("/v1/events/bulk", json=batch, headers=OTHER_HEADERS).json()
    assert len(other["created"]) == 2

    duplicate = client.post(
        "/v1/events/bulk",
        json={"events": [_template_row(external_id="c"), _template_row(external_id="c")]},
        headers=partner_headers,
    )
    assert _errors(duplicate) == {(2, "external_id")}

    single = client.post("/v1/events", json=_template_row(external_id="a"), headers=partner_headers)
    assert _errors(single) == {(None, "external_id")}


def test_bulk_csv_template_imports(client, partner_headers):
    template = client.get("/v1/events/template?format=csv")
    assert template.status_code == 200
    rows = list(csv.DictReader(io.StringIO(template.text)))
    rows.append({**rows[0], "external_id": "second", "price_cents": "900"})
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    upload = {"file": ("events.csv", buffer.getvalue().encode(), "text/csv")}

    response = client.post("/v1/events/bulk", files=upload, headers=partner_headers)
    assert response.status_code == 422
    assert _errors(response) == {(3, "free_entry")}

    rows[1]["free_entry"] = "0"
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    upload = {"file": ("events.csv", buffer.getvalue().encode(), "text/csv")}
    response = client.post("/v1/events/bulk", files=upload, headers=partner_headers)
    assert response.status_code == 200
    assert [event["external_id"] for event in response.json()["created"]] == [
        "lake-yoga-2027-06-05",
        "second",
    ]

    rows[1].update(price_cents="", free_entry="")
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    upload = {"file": ("events.csv", buffer.getvalue().encode(), "text/csv")}
    response = client.post("/v1/events/bulk", files=upload, headers=partner_headers)
    prices = [(e["price_cents"], e["free_entry"]) for e in response.json()["updated"]]
    assert prices == [(0, True), (None, False)]


def test_bulk_file_header_must_match_template(client, partner_headers):
    upload = {"file": ("events.csv", b"title,from_datetime\nRun,2027-06-05T10:00\n", "text/csv")}
    response = client.post("/v1/events/bulk", files=upload, headers=partner_headers)
    assert response.status_code == 422
    [error] = response.json()["errors"]
    assert error["row"] == 1
    assert "Missing: external_id" in error["message"]


def test_bulk_xlsx_reports_spreadsheet_rows(client, partner_headers):
    template = client.get("/v1/events/template?format=xlsx")
    upload = {"file": ("template.xlsx", template.content, "application/octet-stream")}
    preview = client.post("/v1/events/bulk?dry_run=true", files=upload, headers=partner_headers)
    assert (preview.json()["errors"], [row["action"] for row in preview.json()["rows"]]) == (
        [],
        ["create"],
    )

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "events"
    columns = next(csv.reader(io.StringIO(client.get("/v1/events/template").text)))
    sheet.append(columns)
    good = {**_template_row(external_id="x1"), "from_datetime": datetime(2027, 6, 5, 19, 0), "active": 1}
    sheet.append([good.get(column) for column in columns])
    sheet.append([{**good, "external_id": "x2", "latitude": None}.get(column) for column in columns])
    buffer = io.BytesIO()
    workbook.save(buffer)
    upload = {"file": ("events.xlsx", buffer.getvalue(), "application/octet-stream")}

    response = client.post("/v1/events/bulk?dry_run=true", files=upload, headers=partner_headers)
    assert response.status_code == 200
    assert [row["row"] for row in response.json()["rows"]] == [2]
    assert _errors(response) == {(3, "latitude")}


GENEVA_PLACE = "Quai du Mont-Blanc, Genève"
RESOLVED_GENEVA = (46.2074, 6.1559)


def _stub_geocode(monkeypatch, places: dict[str, tuple[float, float] | None]):
    calls: list[str] = []

    def fake(query: str, locale: str | None = None):
        calls.append(query)
        return places.get(query)

    monkeypatch.setattr("apps.fbx_api.routers.events.geocode_place", fake)
    return calls


def _blank_coords(**overrides):
    row = _template_row(**overrides)
    row.pop("latitude", None)
    row.pop("longitude", None)
    return row


def test_bulk_geocodes_blank_coordinates_from_location(client, partner_headers, monkeypatch):
    calls = _stub_geocode(monkeypatch, {GENEVA_PLACE: RESOLVED_GENEVA})
    row = _blank_coords(title="Lakeside talk", location=GENEVA_PLACE, active=1)

    preview = client.post(
        "/v1/events/bulk?dry_run=true", json={"events": [row]}, headers=partner_headers
    )
    assert preview.status_code == 200
    assert preview.json()["errors"] == []
    assert [item["title"] for item in preview.json()["rows"]] == ["Lakeside talk"]

    committed = client.post("/v1/events/bulk", json={"events": [row]}, headers=partner_headers)
    assert committed.status_code == 200
    created = committed.json()["created"][0]
    assert (created["latitude"], created["longitude"]) == RESOLVED_GENEVA
    assert created["location"] == GENEVA_PLACE
    assert created["on_map"] is True
    assert calls == [GENEVA_PLACE, GENEVA_PLACE]


def test_bulk_csv_geocodes_blank_coordinates_from_location(client, partner_headers, monkeypatch):
    _stub_geocode(monkeypatch, {GENEVA_PLACE: RESOLVED_GENEVA})
    values = {column: "" for column in EVENT_COLUMNS}
    values.update(
        {
            "source_locale": "en",
            "title": "Imported talk",
            "location": GENEVA_PLACE,
            "from_datetime": "2027-06-05T19:00",
            "to_datetime": "2027-06-05T20:00",
            "timezone": "Europe/Zurich",
            "active": "1",
        }
    )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=EVENT_COLUMNS)
    writer.writeheader()
    writer.writerow(values)
    upload = {"file": ("events.csv", buffer.getvalue().encode(), "text/csv")}

    response = client.post("/v1/events/bulk", files=upload, headers=partner_headers)
    assert response.status_code == 200
    created = response.json()["created"][0]
    assert (created["latitude"], created["longitude"]) == RESOLVED_GENEVA


def test_bulk_unresolved_address_is_a_row_error(client, partner_headers, monkeypatch):
    _stub_geocode(monkeypatch, {GENEVA_PLACE: None})
    batch = {
        "events": [
            _template_row(title="Pinned", active=1),
            _blank_coords(title="Unknown hall", location="Nowhere Hall 123", active=1),
        ]
    }

    preview = client.post("/v1/events/bulk?dry_run=true", json=batch, headers=partner_headers)
    assert preview.status_code == 200
    assert _errors(preview) == {(2, "location")}
    assert preview.json()["errors"][0]["message"] == (
        "Could not resolve this address to map coordinates"
    )

    committed = client.post("/v1/events/bulk", json=batch, headers=partner_headers)
    assert committed.status_code == 422
    assert committed.json()["created"] == []
    assert client.get("/v1/events?mine=true", headers=partner_headers).json() == []


def test_bulk_keeps_explicit_coordinates(client, partner_headers, monkeypatch):
    calls = _stub_geocode(monkeypatch, {GENEVA_PLACE: RESOLVED_GENEVA})
    row = _template_row(title="Pinned", location=GENEVA_PLACE, active=1)

    committed = client.post("/v1/events/bulk", json={"events": [row]}, headers=partner_headers)
    assert committed.status_code == 200
    created = committed.json()["created"][0]
    assert (created["latitude"], created["longitude"]) == (GENEVA["latitude"], GENEVA["longitude"])
    assert calls == []


def test_bulk_partial_coordinates_are_not_geocoded(client, partner_headers, monkeypatch):
    calls = _stub_geocode(monkeypatch, {GENEVA_PLACE: RESOLVED_GENEVA})
    row = _blank_coords(title="Half pin", location=GENEVA_PLACE, active=1)
    row["latitude"] = 46.2044

    preview = client.post(
        "/v1/events/bulk?dry_run=true", json={"events": [row]}, headers=partner_headers
    )
    assert preview.status_code == 200
    assert (1, "longitude") in _errors(preview)
    assert calls == []


def test_bulk_blank_location_still_requires_public_pin(client, partner_headers, monkeypatch):
    calls = _stub_geocode(monkeypatch, {})
    row = _blank_coords(title="No venue", location="", active=1)

    preview = client.post(
        "/v1/events/bulk?dry_run=true", json={"events": [row]}, headers=partner_headers
    )
    assert _errors(preview) == {(1, "latitude"), (1, "longitude")}
    assert calls == []


def test_bulk_draft_blank_coordinates_still_allowed(client, partner_headers, monkeypatch):
    calls = _stub_geocode(monkeypatch, {GENEVA_PLACE: None})
    row = _blank_coords(title="Draft walk", location=GENEVA_PLACE, active=0)

    committed = client.post("/v1/events/bulk", json={"events": [row]}, headers=partner_headers)
    assert committed.status_code == 200
    created = committed.json()["created"][0]
    assert created["status"] == "draft"
    assert created["latitude"] is None
    assert created["longitude"] is None
    assert created["on_map"] is False
    assert calls == [GENEVA_PLACE]


def _event_body(title: str, starts: str, ends: str, **overrides):
    return {
        "name": title,
        "latitude": GENEVA["latitude"],
        "longitude": GENEVA["longitude"],
        "starts_at": starts,
        "ends_at": ends,
        "is_public": True,
        "active": 1,
        **overrides,
    }


def test_search_hides_ended_events_and_keeps_ongoing(client, partner_headers):
    past_start, past_end = _past_range()
    ongoing_start, ongoing_end = _ongoing_range()
    future_start, future_end = _future_range()

    past = client.post(
        "/v1/events",
        json=_event_body("Ended run", past_start, past_end),
        headers=partner_headers,
    ).json()
    ongoing = client.post(
        "/v1/events",
        json=_event_body("Ongoing run", ongoing_start, ongoing_end),
        headers=partner_headers,
    ).json()
    future = client.post(
        "/v1/events",
        json=_event_body("Future run", future_start, future_end),
        headers=partner_headers,
    ).json()

    assert past["status"] == "published"
    assert past["active"] is True
    assert past["on_map"] is False
    assert ongoing["on_map"] is True
    assert future["on_map"] is True
    assert client.get(f"/v1/events/{past['id']}", headers=partner_headers).json()["on_map"] is False
    assert sorted(_search_titles(client)) == ["Future run", "Ongoing run"]


def test_search_page_is_not_filled_by_ended_events(client, partner_headers):
    past_start, past_end = _past_range()
    past_rows = [
        _template_row(
            title=f"Past {index}",
            external_id=f"past-{index}",
            from_datetime=past_start,
            to_datetime=past_end,
            timezone="UTC",
            active=1,
        )
        for index in range(100)
    ]
    created = client.post("/v1/events/bulk", json={"events": past_rows}, headers=partner_headers)
    assert created.status_code == 200
    assert len(created.json()["created"]) == 100

    future_start, future_end = _future_range()
    client.post(
        "/v1/events",
        json=_event_body("Still ahead", future_start, future_end),
        headers=partner_headers,
    )
    search = client.get("/v1/events/search?lat=46.2044&lng=6.1432&radius=5&limit=100")
    assert search.status_code == 200
    assert [event["title"] for event in search.json()["events"]] == ["Still ahead"]
    assert search.json()["total"] == 1


def test_event_without_end_hides_after_start():
    start = datetime.now(timezone.utc) - timedelta(minutes=5)
    event = Event(
        owner_id="owner",
        name="Open ended",
        starts_at=start,
        ends_at=None,
        is_public=True,
        status=EventStatus.published,
        latitude=GENEVA["latitude"],
        longitude=GENEVA["longitude"],
    )
    assert event_has_ended(event) is True
    event.starts_at = datetime.now(timezone.utc) + timedelta(hours=1)
    assert event_has_ended(event) is False


def test_archive_ended_published_events_updates_every_match(client, partner_headers, db_session):
    past_start, past_end = _past_range()
    ongoing_start, ongoing_end = _ongoing_range()
    future_start, future_end = _future_range()

    geneva_past = client.post(
        "/v1/events",
        json=_event_body("Geneva ended", past_start, past_end),
        headers=partner_headers,
    ).json()
    paris_past = client.post(
        "/v1/events",
        json=_event_body(
            "Paris ended",
            past_start,
            past_end,
            latitude=48.8566,
            longitude=2.3522,
        ),
        headers=partner_headers,
    ).json()
    ongoing = client.post(
        "/v1/events",
        json=_event_body("Still on", ongoing_start, ongoing_end),
        headers=partner_headers,
    ).json()
    future = client.post(
        "/v1/events",
        json=_event_body("Later", future_start, future_end),
        headers=partner_headers,
    ).json()
    draft = client.post(
        "/v1/events",
        json=_event_body("Draft ended", past_start, past_end, active=0),
        headers=partner_headers,
    ).json()

    archived = archive_ended_published_events(db_session)
    db_session.expire_all()
    assert archived == 2

    by_id = {
        event["id"]: event
        for event in client.get("/v1/events?mine=true", headers=partner_headers).json()
    }
    assert by_id[geneva_past["id"]]["status"] == "archived"
    assert by_id[geneva_past["id"]]["active"] is False
    assert by_id[geneva_past["id"]]["on_map"] is False
    assert by_id[paris_past["id"]]["status"] == "archived"
    assert by_id[ongoing["id"]]["status"] == "published"
    assert by_id[ongoing["id"]]["on_map"] is True
    assert by_id[future["id"]]["status"] == "published"
    assert by_id[draft["id"]]["status"] == "draft"
    assert set(_search_titles(client)) == {"Still on", "Later"}


def test_republished_ended_event_stays_off_the_map(client, partner_headers, db_session):
    past_start, past_end = _past_range()
    created = client.post(
        "/v1/events/bulk",
        json={
            "events": [
                _template_row(
                    title="Crawled past",
                    external_id="crawl-past",
                    from_datetime=past_start,
                    to_datetime=past_end,
                    timezone="UTC",
                    active=1,
                )
            ]
        },
        headers=partner_headers,
    ).json()["created"][0]
    assert created["on_map"] is False
    assert _search_titles(client) == []

    archive_ended_published_events(db_session)
    db_session.expire_all()
    archived = client.get(f"/v1/events/{created['id']}", headers=partner_headers).json()
    assert archived["status"] == "archived"

    republished = client.post(
        "/v1/events/bulk",
        json={
            "events": [
                _template_row(
                    title="Crawled past",
                    external_id="crawl-past",
                    from_datetime=past_start,
                    to_datetime=past_end,
                    timezone="UTC",
                    active=1,
                )
            ]
        },
        headers=partner_headers,
    ).json()["updated"][0]
    assert republished["status"] == "published"
    assert republished["active"] is True
    assert republished["on_map"] is False
    assert _search_titles(client) == []


def _seller_business(db_session, uid: str):
    from uuid import uuid4

    from fbx_platform.models import Business, ConnectSeller

    business = Business(id=uuid4(), owner_id=uid, title="Tickets", email=f"{uid}@example.com")
    db_session.add(business)
    db_session.flush()
    db_session.add(
        ConnectSeller(
            business_id=business.id,
            stripe_account_id=f"acct_{uid}",
            card_payments_status="active",
            transfers_status="active",
        )
    )
    db_session.commit()
    return business


def test_an_event_can_opt_in_to_ticket_sales(client, partner_headers, db_session):
    me = client.get("/v1/users/me", headers=partner_headers).json()
    business = _seller_business(db_session, me["id"])
    starts, ends = _future_range()
    created = client.post(
        "/v1/events",
        json={
            "title": "Paid class",
            "from_datetime": starts,
            "to_datetime": ends,
            "price_cents": 2500,
            "currency": "CHF",
            "tickets": {"mode": "fbx", "commission_bps": 1000},
            **GENEVA,
        },
        headers=partner_headers,
    )
    assert created.status_code == 201, created.text
    assert created.json()["business_id"] == str(business.id)


def test_ticket_sale_needs_a_seller_chf_and_fifty_cents(client, partner_headers, db_session):
    me = client.get("/v1/users/me", headers=partner_headers).json()
    business = _seller_business(db_session, me["id"])
    starts, ends = _future_range()
    base = {
        "title": "Paid class",
        "from_datetime": starts,
        "to_datetime": ends,
        "price_cents": 2500,
        "currency": "CHF",
        "tickets": {"mode": "fbx", "commission_bps": 1000},
        **GENEVA,
    }
    euro = client.post("/v1/events", json={**base, "currency": "EUR"}, headers=partner_headers)
    cheap = client.post("/v1/events", json={**base, "price_cents": 49}, headers=partner_headers)
    recurring = client.post(
        "/v1/events", json={**base, "recurrence_rule": "FREQ=WEEKLY"}, headers=partner_headers
    )
    assert euro.status_code == 422
    assert cheap.status_code == 422
    assert recurring.status_code == 422
    assert "currency" in {e["field"] for e in euro.json()["errors"]}
    cleared = client.post("/v1/events", json={**base, "tickets": None}, headers=partner_headers)
    assert cleared.status_code == 201
    assert cleared.json()["business_id"] is None
    patched = client.patch(
        f"/v1/events/{cleared.json()['id']}",
        json={"tickets": {"mode": "fbx", "commission_bps": 1000}},
        headers=partner_headers,
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["business_id"] == str(business.id)


def _published_at(location: str) -> dict:
    return {
        "title": "Yoga",
        "location": location,
        "from_datetime": "2027-06-05T09:00",
        "to_datetime": "2027-06-05T10:00",
        "status": "published",
    }


def test_create_looks_the_address_up(client, partner_headers, monkeypatch):
    _stub_geocode(monkeypatch, {GENEVA_PLACE: RESOLVED_GENEVA})
    res = client.post("/v1/events", json=_published_at(GENEVA_PLACE), headers=partner_headers)
    assert res.status_code == 201
    assert res.json()["status"] == "published"
    assert (res.json()["latitude"], res.json()["longitude"]) == RESOLVED_GENEVA


def test_unknown_address_is_kept_as_draft_and_never_unpublishes(
    client, partner_headers, monkeypatch
):
    _stub_geocode(monkeypatch, {GENEVA_PLACE: RESOLVED_GENEVA, "Nowhere": None})
    draft = client.post("/v1/events", json=_published_at("Nowhere"), headers=partner_headers)
    assert draft.status_code == 201
    assert draft.json()["status"] == "draft"

    live = client.post("/v1/events", json=_published_at(GENEVA_PLACE), headers=partner_headers)
    res = client.patch(
        f"/v1/events/{live.json()['id']}",
        json={"location": "Nowhere", "latitude": None, "longitude": None},
        headers=partner_headers,
    )
    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["location"]


def test_mail_date_of_an_all_day_event_names_it_and_its_hours():
    def when(starts: str, ends: str, all_day: bool = True) -> str:
        event = Event(
            timezone="Europe/Zurich",
            is_all_day=all_day,
            starts_at=datetime.fromisoformat(f"{starts}+01:00"),
            ends_at=datetime.fromisoformat(f"{ends}+01:00"),
        )
        return event_when(event, "de")

    assert when("2027-01-09T09:00", "2027-01-09T18:00") == "2027-01-09 · Ganztägig · 09:00 – 18:00"
    assert when("2027-01-09T00:00", "2027-01-10T00:00") == "2027-01-09 · Ganztägig"
    assert when("2027-01-09T09:00", "2027-01-11T18:00") == (
        "2027-01-09 – 2027-01-11 · Ganztägig · 09:00 – 18:00"
    )
    assert when("2027-01-09T09:00", "2027-01-09T18:00", all_day=False) == "2027-01-09 09:00"
