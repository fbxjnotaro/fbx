from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from fbx_platform.event_expiry import archive_ended_published_events
from fbx_platform.event_media import looks_private, parse_post
from fbx_platform.mailer import outbox
from fbx_platform.models import Event, User, UserRole

OWNER = {"X-Test-Uid": "page-owner", "X-Test-Email": "owner@example.com", "X-Test-Name": "Studio"}
OTHER = {"X-Test-Uid": "page-other", "X-Test-Email": "other@example.com"}
ADMIN = {"X-Test-Uid": "page-admin", "X-Test-Email": "admin@example.com"}
INSTAGRAM = "https://www.instagram.com/p/DAbc_12-x/"
YOUTUBE = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


@pytest.fixture()
def admin(client, db_session):
    uid = client.get("/v1/users/me", headers=ADMIN).json()["id"]
    db_session.get(User, uid).role = UserRole.admin
    db_session.commit()
    return ADMIN


def _create(client, headers=OWNER, **extra):
    start = datetime.now(timezone.utc) + timedelta(days=2)
    body = {
        "title": "Sunset run",
        "from_datetime": start.isoformat(),
        "to_datetime": (start + timedelta(hours=2)).isoformat(),
        "timezone": "Europe/Zurich",
        "latitude": 46.2,
        "longitude": 6.1,
        "organizer_email": "private@example.com",
        "active": True,
        **extra,
    }
    response = client.post("/v1/events", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def _page(client, event, headers=None):
    return client.get(f"/v1/events/{event['id']}/page", headers=headers)


def _patch(client, event, headers=OWNER, **body):
    return client.patch(f"/v1/events/{event['id']}", json=body, headers=headers)


def _with_links(client, *urls, **extra):
    return _create(client, media_urls=list(urls), media_rules_accepted=True, **extra)


@pytest.mark.parametrize(
    ("raw", "url", "embed"),
    [
        (f"{INSTAGRAM}?igsh=abc&img_index=2", INSTAGRAM, f"{INSTAGRAM}embed/"),
        ("instagram.com/studio.x/p/DAbc_12-x", INSTAGRAM, f"{INSTAGRAM}embed/"),
        (
            "https://www.instagram.com/reels/XyZ/",
            "https://www.instagram.com/reel/XyZ/",
            "https://www.instagram.com/reel/XyZ/embed/",
        ),
        (
            "https://youtu.be/dQw4w9WgXcQ?si=x",
            YOUTUBE,
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
        ),
        (
            "https://m.youtube.com/shorts/dQw4w9WgXcQ",
            YOUTUBE,
            "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
        ),
        (
            "https://m.facebook.com/studio/posts/pfbid0abc?ref=x",
            "https://www.facebook.com/studio/posts/pfbid0abc",
            "https://www.facebook.com/plugins/post.php?href=https%3A%2F%2Fwww.facebook.com"
            "%2Fstudio%2Fposts%2Fpfbid0abc&show_text=false",
        ),
        (
            "https://www.facebook.com/photo/?fbid=123&set=a.1",
            "https://www.facebook.com/photo?fbid=123",
            "https://www.facebook.com/plugins/post.php?href=https%3A%2F%2Fwww.facebook.com"
            "%2Fphoto%3Ffbid%3D123&show_text=false",
        ),
        (
            "https://www.facebook.com/watch/?v=99",
            "https://www.facebook.com/watch/?v=99",
            "https://www.facebook.com/plugins/video.php?href=https%3A%2F%2Fwww.facebook.com"
            "%2Fwatch%2F%3Fv%3D99&show_text=false",
        ),
    ],
)
def test_post_links_are_rebuilt(raw, url, embed):
    post = parse_post(raw)
    assert (post.url, post.embed_url) == (url, embed)


@pytest.mark.parametrize(
    "raw",
    [
        "https://www.instagram.com/studio/",
        "https://www.instagram.com/stories/studio/1/",
        "https://www.instagram.com.evil.example/p/abc/",
        "https://evil.example/https://www.instagram.com/p/abc/",
        "https://www.instagram.com@evil.example/p/abc/",
        "https://www.facebook.com/studio",
        "https://www.facebook.com/photo/?fbid=",
        "https://www.youtube.com/watch?v=short",
        "https://www.youtube.com/@studio",
        "javascript:alert(1)//instagram.com/p/abc/",
        "https://[broken/p/abc",
    ],
)
def test_other_links_are_refused(raw):
    assert parse_post(raw) is None


def test_page_opens_without_account_and_keeps_private_fields_out(client):
    event = _create(client)
    response = _page(client, event)
    assert response.status_code == 200
    page = response.json()
    assert page["title"] == "Sunset run"
    assert page["host"]["name"] == "Studio"
    assert page["timezone"] == "Europe/Zurich"
    assert page["ended"] is False
    assert "private@example.com" not in response.text
    assert "owner@example.com" not in response.text

    found = client.get("/v1/events/search?lat=46.2&lng=6.1&radius=5").json()["events"]
    assert [item["page_id"] for item in found] == [event["id"]]


@pytest.mark.parametrize("extra", [{"active": False}, {"is_public": False}, {"status": "archived", "active": None}])
def test_unpublished_events_have_no_page(client, extra):
    event = _create(client, **extra)
    assert _page(client, event).status_code == 404
    assert _page(client, event, OWNER).status_code == 404
    assert _report(client, event).status_code == 404


def test_page_hides_offers_from_visitors_when_plus_is_on(client, monkeypatch):
    from fbx_platform.config import get_settings

    monkeypatch.setattr(get_settings(), "plus_enabled", True)
    event = _create(client, free_food=True, free_offer="Soup for all")
    response = _page(client, event)
    assert response.json()["free_offer"] is None
    assert "free_food" not in response.json()["tags"]
    assert _page(client, event, OWNER).json()["free_offer"] == "Soup for all"


def test_link_survives_the_end_but_not_a_withdrawal(client, db_session):
    event = _create(client)
    later = datetime.now(timezone.utc) + timedelta(days=5)
    assert archive_ended_published_events(db_session, later) == 1
    db_session.expire_all()
    assert _page(client, event).status_code == 200

    # Editing the ended event keeps the page; publishing and archiving by hand takes it down.
    assert _patch(client, event, title="Sunset run 2027").status_code == 200
    assert _page(client, event).json()["title"] == "Sunset run 2027"
    assert _patch(client, event, status="published").status_code == 200
    assert _patch(client, event, status="archived").status_code == 200
    assert _page(client, event).status_code == 404


def test_page_says_when_the_event_ended(client):
    end = datetime.now(timezone.utc) - timedelta(hours=1)
    event = _create(
        client,
        from_datetime=(end - timedelta(hours=1)).isoformat(),
        to_datetime=end.isoformat(),
    )
    assert _page(client, event).json()["ended"] is True


def test_new_links_wait_for_the_admin(client, admin):
    event = _with_links(client, INSTAGRAM, YOUTUBE)
    assert [m["status"] for m in event["media"]] == ["pending", "pending"]
    assert _page(client, event).json()["media"] == []
    # Another account learns nothing about links that wait.
    assert client.get(f"/v1/events/{event['id']}", headers=OTHER).json()["media"] is None

    waiting = client.get("/v1/admin/moderation", headers=admin).json()["media"]
    first = next(m for m in waiting if m["url"] == INSTAGRAM)
    assert first["owner_email"] == "owner@example.com"
    decide = f"/v1/admin/media/{first['id']}"
    assert client.post(decide, json={"status": "approved"}, headers=admin).status_code == 204
    assert _page(client, event).json()["media"] == [
        {"platform": "instagram", "url": INSTAGRAM, "embed_url": f"{INSTAGRAM}embed/"}
    ]

    # An approved link stays approved; the one that replaces the other waits.
    other = "https://www.instagram.com/p/other/"
    changed = _patch(client, event, media_urls=[other, INSTAGRAM], media_rules_accepted=True).json()
    assert [(m["url"], m["status"]) for m in changed["media"]] == [
        (other, "pending"),
        (INSTAGRAM, "approved"),
    ]
    # A change that does not name the links leaves them alone.
    assert len(_patch(client, event, title="New").json()["media"]) == 2

    assert client.post(decide, json={"status": "rejected"}, headers=admin).status_code == 204
    assert _page(client, event).json()["media"] == []
    again = _patch(client, event, media_urls=[INSTAGRAM], media_rules_accepted=True).json()
    assert [m["status"] for m in again["media"]] == ["rejected"]
    assert _patch(client, event, media_urls=[]).json()["media"] == []


def test_a_link_the_admin_adds_needs_no_second_approval(client, admin):
    event = _with_links(client, INSTAGRAM)
    changed = _patch(
        client, event, admin, media_urls=[INSTAGRAM, YOUTUBE], media_rules_accepted=True
    ).json()
    assert [m["status"] for m in changed["media"]] == ["pending", "approved"]


@pytest.mark.parametrize(
    "body",
    [
        {"media_urls": [INSTAGRAM, YOUTUBE, "https://www.instagram.com/p/third/"], "media_rules_accepted": True},
        {"media_urls": ["https://example.com/a.jpg"], "media_rules_accepted": True},
        {"media_urls": [INSTAGRAM]},
        {"media_urls": INSTAGRAM, "media_rules_accepted": True},
    ],
)
def test_bad_links_change_nothing(client, body):
    event = _create(client)
    response = _patch(client, event, title="Changed", **body)
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "media_urls"
    current = client.get(f"/v1/events/{event['id']}", headers=OWNER).json()
    assert (current["name"], current["media"]) == ("Sunset run", [])


def test_the_same_post_twice_counts_once(client):
    event = _with_links(client, INSTAGRAM, f"{INSTAGRAM}?igsh=1", YOUTUBE)
    assert len(event["media"]) == 2


def _report(client, event, ip="198.51.100.1", **body):
    return client.post(
        f"/v1/events/{event['id']}/report",
        json={"reason": "sexist", "message": " bad ", **body},
        headers={"X-Forwarded-For": ip},
    )


def test_anyone_can_report_and_the_admin_settles_it(client, admin, db_session):
    event = _create(client)
    assert _report(client, event).status_code == 204
    assert _report(client, event, reason="nonsense").status_code == 422
    (report,) = client.get("/v1/admin/moderation", headers=admin).json()["reports"]
    assert (report["event_id"], report["reason"], report["message"]) == (event["id"], "sexist", "bad")
    assert client.delete(f"/v1/admin/reports/{report['id']}", headers=admin).status_code == 204
    assert client.get("/v1/admin/moderation", headers=admin).json()["reports"] == []


def test_reports_are_limited_per_address_and_per_event(client, admin):
    event = _create(client)
    answers = [_report(client, event, ip="198.51.100.9").status_code for _ in range(11)]
    assert answers == [204] * 10 + [429]
    for number in range(15):
        assert _report(client, event, ip=f"203.0.113.{number}").status_code == 204
    assert len(client.get("/v1/admin/moderation", headers=admin).json()["reports"]) == 20


PRIVATE = "https://www.instagram.com/p/BDCv87dA9R_ibz5dUgymJjtGo2XiKl7o42gCQc0/"


def test_a_private_account_shows_in_the_address():
    assert looks_private(parse_post(PRIVATE).url)
    assert looks_private(PRIVATE.replace("/p/", "/reel/"))
    assert not any(looks_private(url) for url in (INSTAGRAM, YOUTUBE))


def test_only_the_owner_sees_what_waits(client, admin):
    event = _with_links(client, INSTAGRAM)
    waiting = [{"url": INSTAGRAM, "platform": "instagram", "status": "pending"}]
    assert _page(client, event, OWNER).json()["hidden_media"] == waiting
    for headers in (None, OTHER, admin):
        page = _page(client, event, headers).json()
        assert (page["media"], page["hidden_media"]) == ([], None)
    (media,) = client.get("/v1/admin/moderation", headers=admin).json()["media"]
    client.post(f"/v1/admin/media/{media['id']}", json={"status": "approved"}, headers=admin)
    page = _page(client, event, OWNER).json()
    assert (len(page["media"]), page["hidden_media"]) == (1, [])


def test_the_admin_gets_an_email_for_each_new_link(client, admin):
    outbox.clear()
    event = _with_links(client, INSTAGRAM)
    (mail,) = outbox
    assert mail.to == "admin@example.com"
    assert INSTAGRAM in mail.body and "/adminx7ua/fotos" in mail.body
    assert "private" not in mail.body
    _patch(client, event, media_urls=[INSTAGRAM], title="Renamed")
    assert len(outbox) == 1
    _patch(client, event, media_urls=[INSTAGRAM, PRIVATE], media_rules_accepted=True)
    assert len(outbox) == 2
    assert "private account" in outbox[-1].body and INSTAGRAM not in outbox[-1].body
    _patch(client, event, admin, media_urls=[YOUTUBE], media_rules_accepted=True)
    assert len(outbox) == 2


def test_the_admin_gets_an_email_for_a_report_without_its_text(client, admin):
    event = _create(client)
    outbox.clear()
    _report(client, event, message="call me at 079")
    (mail,) = outbox
    assert mail.to == "admin@example.com"
    assert "sexist" in mail.body and "079" not in mail.body


def test_a_failed_email_does_not_fail_the_save(client, admin, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("Resend unreachable")

    monkeypatch.setattr("fbx_platform.moderation_mail.send_email", broken)
    event = _with_links(client, INSTAGRAM)
    assert _report(client, event).status_code == 204


def test_only_the_admin_moderates(client):
    assert client.get("/v1/admin/moderation", headers=OWNER).status_code == 403
    assert (
        client.post(f"/v1/admin/media/{uuid4()}", json={"status": "approved"}, headers=OWNER).status_code
        == 403
    )
    assert client.delete(f"/v1/admin/reports/{uuid4()}", headers=OWNER).status_code == 403


def test_bulk_rows_do_not_touch_links(client, db_session):
    event = _with_links(client, INSTAGRAM, external_id="run-1")
    start = datetime.now(timezone.utc) + timedelta(days=3)
    row = {
        "external_id": "run-1",
        "title": "Imported again",
        "from_datetime": start.isoformat(),
        "to_datetime": (start + timedelta(hours=1)).isoformat(),
    }
    assert client.post("/v1/events/bulk", json={"events": [row]}, headers=OWNER).status_code == 200
    from uuid import UUID

    assert len(db_session.get(Event, UUID(event["id"])).media) == 1
