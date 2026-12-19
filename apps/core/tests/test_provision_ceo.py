from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.fbx_api.main import app
from fbx_platform.cli import main
from fbx_platform.config import get_settings
from fbx_platform.models import User, UserProfile, UserRole
from fbx_platform.provision import ProvisionError, provision_ceo

PASSWORD = "correct horse battery"
CEO = "ceo@example.ch"


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def log_in(email: str, password: str = PASSWORD) -> TestClient:
    client = TestClient(app)
    response = client.post("/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return client


def test_provision_creates_verified_admin_who_can_log_in(client, db_session: Session):
    outcome, generated = provision_ceo(db_session, " CEO@Example.ch ", PASSWORD)

    assert outcome == "created"
    assert generated is None
    session = log_in(CEO)
    me = session.get("/v1/me")
    assert me.status_code == 200
    assert me.json()["email"] == CEO
    assert me.json()["role"] == "admin"
    assert me.json()["email_verified"] is True


def test_provision_promotes_an_existing_unverified_user(client, db_session: Session):
    assert (
        client.post("/v1/auth/register", json={"email": CEO, "password": PASSWORD}).status_code
        == 202
    )
    blocked = TestClient(app).post("/v1/auth/login", json={"email": CEO, "password": PASSWORD})
    assert blocked.status_code == 403

    outcome, generated = provision_ceo(db_session, CEO)

    assert outcome == "updated"
    assert generated is None
    me = log_in(CEO).get("/v1/me")
    assert me.json()["role"] == "admin"
    assert me.json()["email_verified"] is True


def test_provision_is_idempotent_and_keeps_the_password(client, db_session: Session):
    provision_ceo(db_session, CEO, PASSWORD)
    outcome, generated = provision_ceo(db_session, CEO, "another long passphrase")

    assert outcome == "already_admin"
    assert generated is None
    log_in(CEO, PASSWORD)
    stale = TestClient(app).post(
        "/v1/auth/login", json={"email": CEO, "password": "another long passphrase"}
    )
    assert stale.status_code == 401


def test_provision_refuses_a_second_admin(db_session: Session):
    provision_ceo(db_session, CEO, PASSWORD)

    with pytest.raises(ProvisionError) as error:
        provision_ceo(db_session, "other@example.ch", PASSWORD)
    assert error.value.code == "admin_exists"


def test_provision_sets_a_password_when_the_account_has_none(client, db_session: Session):
    user = User(email=CEO, password_hash=None, role=UserRole.common)
    db_session.add(user)
    db_session.flush()
    db_session.add(UserProfile(user_id=user.id, interests=[], capabilities={}))
    db_session.commit()

    outcome, generated = provision_ceo(db_session, CEO)

    assert outcome == "updated"
    assert generated is not None
    log_in(CEO, generated)


def test_cli_reads_email_from_env_and_prints_a_generated_password(
    client, db_session: Session, monkeypatch, capsys
):
    @contextmanager
    def session_local():
        yield db_session

    monkeypatch.setattr("fbx_platform.cli.SessionLocal", session_local)
    monkeypatch.setenv("FBX_CEO_EMAIL", CEO)
    monkeypatch.delenv("FBX_CEO_PASSWORD", raising=False)
    get_settings.cache_clear()

    assert main(["provision-ceo"]) == 0
    out = capsys.readouterr().out
    assert "Created Admin c***@example.ch." in out
    password = out.split("Generated password (shown once): ", 1)[1].strip()
    log_in(CEO, password)

    assert main(["provision-ceo"]) == 0
    again = capsys.readouterr().out
    assert "already an active Admin" in again
    assert "Generated password" not in again


def test_cli_requires_fbx_ceo_email(monkeypatch, capsys):
    monkeypatch.delenv("FBX_CEO_EMAIL", raising=False)
    get_settings.cache_clear()
    assert main(["provision-ceo"]) == 2
    assert "FBX_CEO_EMAIL is not set" in capsys.readouterr().err


def test_cli_rejects_a_short_password(client, db_session: Session, monkeypatch, capsys):
    @contextmanager
    def session_local():
        yield db_session

    monkeypatch.setattr("fbx_platform.cli.SessionLocal", session_local)
    monkeypatch.setenv("FBX_CEO_EMAIL", CEO)
    monkeypatch.setenv("FBX_CEO_PASSWORD", "short")
    get_settings.cache_clear()

    assert main(["provision-ceo"]) == 1
    assert "password_too_weak" in capsys.readouterr().err
    assert db_session.scalar(select(User).where(User.email == CEO)) is None
