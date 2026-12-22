import time
import urllib.parse

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from apps.fbx_api.main import app
from fbx_platform import google_auth, mailer
from fbx_platform.config import get_settings
from fbx_platform.google_auth import GoogleAuthError, GoogleIdentityClaims
from fbx_platform.models import User, UserStatus

PASSWORD = "correct horse battery"
GOOGLE_CLIENT = "fbx-test.apps.googleusercontent.com"
_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def _google_settings(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", GOOGLE_CLIENT)
    monkeypatch.setattr(settings, "google_client_secret", "google-test-secret")
    monkeypatch.setattr(settings, "public_web_url", "http://localhost:3000")
    mailer.outbox.clear()
    yield
    mailer.outbox.clear()


def new_client() -> TestClient:
    return TestClient(app)


def start(client: TestClient) -> dict:
    response = client.post("/v1/auth/google/start", json={"locale": "en"})
    assert response.status_code == 200, response.text
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(response.json()["authorize_url"]).query))


def identify_as(**claims):
    def fake_identify(*, code: str, code_verifier: str, nonce: str) -> GoogleIdentityClaims:
        if code == "bad-code":
            raise GoogleAuthError("rejected")
        return GoogleIdentityClaims(
            issuer="https://accounts.google.com",
            subject=claims.get("sub", "g-1"),
            email=claims.get("email", "lea@gmail.com"),
            email_trusted=claims.get("email_trusted", True),
            name=claims.get("name", "Lea Meier"),
        )

    return fake_identify


def finish(client: TestClient, query: dict, **params) -> tuple[str, dict]:
    response = client.get(
        "/v1/auth/google/callback",
        params={"state": query["state"], **params},
        follow_redirects=False,
    )
    assert response.status_code == 303, response.text
    location = urllib.parse.urlsplit(response.headers["location"])
    fragment = dict(urllib.parse.parse_qsl(location.fragment))
    return location.path, fragment


def google_token(key=_KEY, **claims) -> str:
    now = int(time.time())
    base = {
        "iss": "https://accounts.google.com",
        "aud": GOOGLE_CLIENT,
        "sub": "1234",
        "iat": now,
        "exp": now + 300,
        "nonce": "n-1",
    }
    return jwt.encode({**base, **claims}, key, algorithm="RS256")


def test_start_without_keys_signs_nobody_in(client, db_session: Session, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", "")
    monkeypatch.setattr(settings, "google_client_secret", "")
    response = client.post("/v1/auth/google/start", json={})
    assert response.status_code == 404
    assert response.json()["detail"] == "provider_unavailable"
    assert "authorize_url" not in response.json()
    assert db_session.execute(text("SELECT count(*) FROM google_logins")).scalar_one() == 0
    assert client.get("/v1/me").status_code == 401


def test_live_start_goes_to_google_with_pkce(client):
    query = start(client)
    assert query["client_id"] == GOOGLE_CLIENT
    assert query["redirect_uri"] == "http://localhost:3000/v1/auth/google/callback"
    assert query["code_challenge_method"] == "S256"
    assert query["response_type"] == "code"
    assert query["state"] and query["nonce"]
    assert "client_secret" not in query


def test_new_google_user_signs_up_verified(client, db_session: Session, monkeypatch):
    monkeypatch.setattr(google_auth, "identify", identify_as())
    query = start(client)
    path, fragment = finish(client, query, code="ok")
    assert path == "/signup"
    assert fragment["google"] == "signup"
    pending = client.post("/v1/auth/google/pending", json={"ticket": fragment["ticket"]})
    assert pending.status_code == 200
    assert pending.json()["email"] == "lea@gmail.com"
    created = client.post(
        "/v1/auth/google/signup",
        json={
            "ticket": fragment["ticket"],
            "name": "Lea Meier",
            "email": "lea@gmail.com",
            "accept_terms": True,
        },
    )
    assert created.status_code == 200, created.text
    assert created.json()["email_verified"] is True
    assert client.get("/v1/me").json()["email"] == "lea@gmail.com"
    user = db_session.execute(text("SELECT password_hash FROM users WHERE email = 'lea@gmail.com'")).one()
    assert user.password_hash is None


def test_returning_google_user_signs_in(client, monkeypatch):
    monkeypatch.setattr(google_auth, "identify", identify_as())
    query = start(client)
    _, fragment = finish(client, query, code="ok")
    client.post(
        "/v1/auth/google/signup",
        json={
            "ticket": fragment["ticket"],
            "name": "Lea Meier",
            "email": "lea@gmail.com",
            "accept_terms": True,
        },
    )
    again = new_client()
    query = start(again)
    path, fragment = finish(again, query, code="ok")
    assert path == "/login"
    assert fragment == {"google": "signed_in"}
    assert again.get("/v1/me").json()["email"] == "lea@gmail.com"


def test_existing_password_account_requires_the_password(client, monkeypatch):
    monkeypatch.setattr(google_auth, "identify", identify_as(email="lea@gmail.com"))
    assert client.post("/v1/auth/register", json={"email": "lea@gmail.com", "password": PASSWORD}).status_code == 202
    token = mailer.outbox[-1].body.split("#token=", 1)[1].split()[0]
    assert client.post("/v1/auth/verify-email", json={"token": token}).status_code == 204
    query = start(client)
    path, fragment = finish(client, query, code="ok")
    assert path == "/login"
    assert fragment["google"] == "link_required"
    refused = client.post(
        "/v1/auth/google/link",
        json={"ticket": fragment["ticket"], "email": "lea@gmail.com", "password": "wrong horse battery"},
    )
    assert refused.status_code == 401
    linked = client.post(
        "/v1/auth/google/link",
        json={"ticket": fragment["ticket"], "email": "lea@gmail.com", "password": PASSWORD},
    )
    assert linked.status_code == 200, linked.text
    assert client.get("/v1/me").json()["email"] == "lea@gmail.com"


def test_cancelled_consent_and_reused_state_sign_nobody_in(client, monkeypatch):
    monkeypatch.setattr(google_auth, "identify", identify_as())
    query = start(client)
    _, fragment = finish(client, query, error="access_denied")
    assert fragment == {"google": "cancelled"}
    _, fragment = finish(client, query, code="ok")
    assert fragment == {"google": "expired"}
    assert client.get("/v1/me").status_code == 401


def test_rejected_google_code_signs_nobody_in(client, monkeypatch):
    monkeypatch.setattr(google_auth, "identify", identify_as())
    query = start(client)
    _, fragment = finish(client, query, code="bad-code")
    assert fragment == {"google": "unavailable"}
    assert client.get("/v1/me").status_code == 401


def test_disabled_account_cannot_sign_in_with_google(client, db_session: Session, monkeypatch):
    monkeypatch.setattr(google_auth, "identify", identify_as())
    query = start(client)
    _, fragment = finish(client, query, code="ok")
    client.post(
        "/v1/auth/google/signup",
        json={
            "ticket": fragment["ticket"],
            "name": "Lea Meier",
            "email": "lea@gmail.com",
            "accept_terms": True,
        },
    )
    user = db_session.query(User).filter_by(email="lea@gmail.com").one()
    user.status = UserStatus.disabled
    db_session.commit()
    again = new_client()
    query = start(again)
    _, fragment = finish(again, query, code="ok")
    assert fragment == {"google": "account_unavailable"}
    assert again.get("/v1/me").status_code == 401


def test_untrusted_google_email_can_resend_verification(client, monkeypatch):
    monkeypatch.setattr(
        google_auth,
        "identify",
        identify_as(email="lea@example.ch", email_trusted=False),
    )
    query = start(client)
    _, fragment = finish(client, query, code="ok")
    created = client.post(
        "/v1/auth/google/signup",
        json={
            "ticket": fragment["ticket"],
            "name": "Lea Meier",
            "email": "lea@example.ch",
            "accept_terms": True,
        },
    )
    assert created.status_code == 200
    assert created.json()["email_verified"] is False
    mailer.outbox.clear()
    resent = client.post("/v1/auth/verify-email/resend", json={"email": "lea@example.ch"})
    assert resent.status_code == 202
    assert mailer.outbox and mailer.outbox[-1].to == "lea@example.ch"


def test_google_id_token_checks(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "google_client_id", GOOGLE_CLIENT)
    monkeypatch.setattr(google_auth, "_signing_key", lambda _token: _KEY.public_key())
    identity = google_auth.identity_from_id_token(
        google_token(email="lea@gmail.com", email_verified=True, name="Lea"),
        "n-1",
    )
    assert identity.subject == "1234" and identity.email_trusted is True
    with pytest.raises(GoogleAuthError):
        google_auth.identity_from_id_token(google_token(key=_OTHER_KEY), "n-1")
    with pytest.raises(GoogleAuthError):
        google_auth.identity_from_id_token(google_token(nonce="replayed"), "n-1")
