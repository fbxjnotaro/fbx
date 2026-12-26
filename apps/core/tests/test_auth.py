import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from apps.fbx_api.main import app
from fbx_platform import mailer
from fbx_platform.config import get_settings

PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def _empty_outbox():
    mailer.outbox.clear()
    yield
    mailer.outbox.clear()


def last_token(to: str) -> str:
    message = next(m for m in reversed(mailer.outbox) if m.to == to)
    return message.body.split("#token=", 1)[1].split()[0]


def new_client() -> TestClient:
    return TestClient(app)


def sign_up(client: TestClient, email: str, password: str = PASSWORD) -> None:
    assert client.post("/v1/auth/register", json={"email": email, "password": password}).status_code == 202
    assert client.post("/v1/auth/verify-email", json={"token": last_token(email)}).status_code == 204


def log_in(email: str, password: str = PASSWORD) -> TestClient:
    client = new_client()
    response = client.post("/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return client


def test_login_sets_http_only_session_cookie(client):
    sign_up(client, "lea@example.ch")
    response = new_client().post(
        "/v1/auth/login", json={"email": " Lea@Example.ch ", "password": PASSWORD}
    )

    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert cookie.startswith("fbx_session=")
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Path=/" in cookie
    body = response.json()
    assert body == {
        "id": body["id"],
        "email": "lea@example.ch",
        "display_name": None,
        "email_verified": True,
        "role": "common",
    }


def test_me_returns_the_session_user(client):
    sign_up(client, "lea@example.ch")
    session = log_in("lea@example.ch")

    me = session.get("/v1/me")
    assert me.status_code == 200
    assert me.json()["email"] == "lea@example.ch"
    assert new_client().get("/v1/me").status_code == 401


def test_session_token_is_stored_as_sha256(client, db_session: Session):
    sign_up(client, "lea@example.ch")
    token = log_in("lea@example.ch").cookies["fbx_session"]

    stored = db_session.execute(text("SELECT token_hash FROM sessions")).scalar_one()
    assert stored == hashlib.sha256(token.encode()).hexdigest()
    assert token not in stored


def test_logout_revokes_the_session(client):
    sign_up(client, "lea@example.ch")
    session = log_in("lea@example.ch")
    token = session.cookies["fbx_session"]

    logout = session.post("/v1/auth/logout")
    assert logout.status_code == 204
    assert 'fbx_session=""' in logout.headers["set-cookie"]
    replay = new_client()
    replay.cookies.set("fbx_session", token)
    assert replay.get("/v1/me").status_code == 401


def test_expired_session_is_rejected(client, db_session: Session):
    sign_up(client, "lea@example.ch")
    session = log_in("lea@example.ch")
    past = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.execute(text("UPDATE sessions SET expires_at = :t"), {"t": past})
    db_session.commit()

    assert session.get("/v1/me").status_code == 401


def test_wrong_password_and_unknown_email_look_the_same(client):
    sign_up(client, "lea@example.ch")
    wrong = new_client().post(
        "/v1/auth/login", json={"email": "lea@example.ch", "password": "nope nope nope"}
    )
    unknown = new_client().post(
        "/v1/auth/login", json={"email": "ghost@example.ch", "password": "nope nope nope"}
    )

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "invalid_credentials"}
    assert "set-cookie" not in wrong.headers


def test_register_accepts_without_a_session_and_hides_known_addresses(client):
    first = client.post("/v1/auth/register", json={"email": "lea@example.ch", "password": PASSWORD})
    again = client.post(
        "/v1/auth/register", json={"email": "LEA@example.ch", "password": "another long passphrase"}
    )

    assert first.status_code == again.status_code == 202
    assert first.json() == again.json() == {"status": "accepted"}
    assert "set-cookie" not in first.headers and "set-cookie" not in again.headers
    blocked = new_client().post("/v1/auth/login", json={"email": "lea@example.ch", "password": PASSWORD})
    assert (blocked.status_code, blocked.json()["detail"]) == (403, "email_not_verified")

    assert client.post("/v1/auth/verify-email", json={"token": last_token("lea@example.ch")}).status_code == 204
    log_in("lea@example.ch")
    overwritten = new_client().post(
        "/v1/auth/login", json={"email": "lea@example.ch", "password": "another long passphrase"}
    )
    assert overwritten.status_code == 401


def test_register_refuses_short_passwords(client):
    response = client.post("/v1/auth/register", json={"email": "lea@example.ch", "password": "elevenchars"})
    assert (response.status_code, response.json()["detail"]) == (422, "password_too_weak")
    assert list(mailer.outbox) == []


def test_verification_link_works_once(client):
    client.post("/v1/auth/register", json={"email": "lea@example.ch", "password": PASSWORD})
    token = last_token("lea@example.ch")

    assert client.post("/v1/auth/verify-email", json={"token": token}).status_code == 204
    reused = client.post("/v1/auth/verify-email", json={"token": token})
    assert (reused.status_code, reused.json()["detail"]) == (400, "verification_invalid")


def test_resend_verification_sends_a_new_link(client):
    client.post("/v1/auth/register", json={"email": "lea@example.ch", "password": PASSWORD})
    first = last_token("lea@example.ch")

    resent = client.post("/v1/auth/verify-email/resend", json={"email": "lea@example.ch"})
    unknown = client.post("/v1/auth/verify-email/resend", json={"email": "ghost@example.ch"})
    assert resent.status_code == unknown.status_code == 202
    second = last_token("lea@example.ch")
    assert second != first
    assert client.post("/v1/auth/verify-email", json={"token": first}).status_code == 400
    assert client.post("/v1/auth/verify-email", json={"token": second}).status_code == 204


def test_password_reset_flow(client):
    sign_up(client, "lea@example.ch")
    old_session = log_in("lea@example.ch")
    mailer.outbox.clear()

    assert client.post("/v1/auth/password-reset", json={"email": "ghost@example.ch"}).status_code == 202
    assert list(mailer.outbox) == []
    assert client.post("/v1/auth/password-reset", json={"email": "lea@example.ch"}).status_code == 202
    token = last_token("lea@example.ch")

    confirm = {"token": token, "password": "a brand new passphrase"}
    assert client.post("/v1/auth/password-reset/confirm", json=confirm).status_code == 204
    assert old_session.get("/v1/me").status_code == 401
    log_in("lea@example.ch", "a brand new passphrase")
    stale = new_client().post("/v1/auth/login", json={"email": "lea@example.ch", "password": PASSWORD})
    assert stale.status_code == 401

    reused = client.post("/v1/auth/password-reset/confirm", json=confirm)
    assert (reused.status_code, reused.json()["detail"]) == (400, "reset_token_invalid")


def test_auth_emails_are_html_with_logo_and_clickable_links(client):
    web = "http://localhost:3000"
    client.post("/v1/auth/register", json={"email": "lea@example.ch", "password": PASSWORD})
    assert client.post("/v1/auth/verify-email", json={"token": last_token("lea@example.ch")}).status_code == 204
    client.post("/v1/auth/register", json={"email": "lea@example.ch", "password": PASSWORD})
    client.post("/v1/auth/password-reset", json={"email": "lea@example.ch"})

    verification, guidance, reset = mailer.outbox
    expected = [
        (verification, [f"{web}/verify-email#token="]),
        (guidance, [f"{web}/login", f"{web}/forgot-password"]),
        (reset, [f"{web}/reset-password#token="]),
    ]
    for message, prefixes in expected:
        assert 'src="cid:fbx-logo"' in message.html
        for prefix in prefixes:
            [link] = [word for word in message.body.split() if word.startswith(prefix)]
            assert f'<a href="{link}"' in message.html


def test_expired_password_reset_is_refused(client, db_session: Session):
    sign_up(client, "lea@example.ch")
    client.post("/v1/auth/password-reset", json={"email": "lea@example.ch"})
    token = last_token("lea@example.ch")
    past = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.execute(text("UPDATE password_resets SET expires_at = :t"), {"t": past})
    db_session.commit()

    response = client.post(
        "/v1/auth/password-reset/confirm", json={"token": token, "password": "a brand new passphrase"}
    )
    assert response.status_code == 400
    log_in("lea@example.ch")


def test_x_test_uid_authenticates_data_endpoints_but_is_not_a_session(client):
    headers = {"X-Test-Uid": "dev-organizer", "X-Test-Email": "dev@example.com"}

    me = client.get("/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["id"] == "dev-organizer"
    assert client.get("/v1/me", headers=headers).status_code == 401


def test_x_test_uid_is_ignored_when_disabled(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_allow_test_header", False)

    response = client.get("/v1/users/me", headers={"X-Test-Uid": "dev-organizer"})
    assert response.status_code == 401
