import re
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from fbx_platform import cli, mailer, second_factor
from fbx_platform.auth import confirm_password_reset, request_password_reset, start_session
from fbx_platform.config import get_settings
from fbx_platform.models import SecondFactor, User, UserSession

BASE = "/v1/auth/second-factor"


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setattr(get_settings(), "second_factor_key", Fernet.generate_key().decode())
    mailer.outbox.clear()


@pytest.fixture()
def clock(monkeypatch):
    """A clock that only moves when a test says so. Sessions run on it too."""

    class Clock:
        now = 1_800_000_000.0

        def advance(self, **delta):
            self.now += timedelta(**delta).total_seconds()

    clock = Clock()
    monkeypatch.setattr(second_factor.time, "time", lambda: clock.now)
    for module in ("auth", "second_factor"):
        monkeypatch.setattr(
            f"fbx_platform.{module}.utcnow",
            lambda: datetime.fromtimestamp(clock.now, timezone.utc),
        )
    return clock


@pytest.fixture()
def user(db_session, clock):
    user = User(email="seller@example.com", email_verified_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture()
def browser(client, db_session, user):
    """Another call gives another browser signed in to the same account."""

    def open_browser(account=user) -> TestClient:
        browser = TestClient(client.app)
        token = start_session(db_session, account)
        db_session.commit()
        browser.cookies.set(get_settings().session_cookie_name, token)
        return browser

    return open_browser


def _mailed_code() -> str:
    return re.search(r"\b\d{6}\b", mailer.outbox[-1].body)[0]


def _begin(browser) -> str:
    assert browser.post(f"{BASE}/setup").status_code == 202
    answer = browser.post(f"{BASE}/setup/email", json={"code": _mailed_code()})
    assert answer.status_code == 200, answer.text
    assert answer.headers["Cache-Control"] == "no-store"
    assert answer.json()["qr_image"].startswith("data:image/svg+xml")
    return answer.json()["secret"]


def _app_code(secret, clock) -> str:
    return second_factor.totp(secret, int(clock.now) // 30)


def _set_up(browser, clock) -> tuple[str, list[str]]:
    secret = _begin(browser)
    answer = browser.post(f"{BASE}/setup/app", json={"code": _app_code(secret, clock)})
    assert answer.status_code == 200, answer.text
    return secret, answer.json()["recovery_codes"]


def _verify(browser, code):
    answer = browser.post(f"{BASE}/verify", json={"code": code})
    return answer.status_code, answer.json()["detail"] if answer.content else None


def _status(browser):
    return browser.get(BASE).json()


OK = (204, None)
WRONG = (400, "code_invalid")
LOCKED = (429, "second_factor_locked")


@pytest.mark.parametrize(
    ("seconds", "code"),
    [(59, "287082"), (1111111109, "081804"), (1234567890, "005924"), (20000000000, "353130")],
)
def test_codes_match_rfc_6238(seconds, code):
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    assert second_factor.totp(secret, seconds // 30) == code


def test_setting_up_opens_this_browser_only(browser, clock, db_session):
    here, there = browser(), browser()
    assert _status(here) == {"enabled": False, "verified": False, "recovery_codes_left": 0}
    secret, codes = _set_up(here, clock)
    assert len(set(codes)) == 10
    assert _status(here) == {"enabled": True, "verified": True, "recovery_codes_left": 10}
    assert _status(there)["verified"] is False
    assert secret not in db_session.query(SecondFactor).one().secret_encrypted


def test_the_code_lasts_a_limited_time(browser, clock):
    here = browser()
    secret, _ = _set_up(here, clock)
    clock.advance(minutes=29)
    assert _status(here)["verified"] is True
    clock.advance(minutes=1)
    assert _status(here)["verified"] is False
    assert _verify(here, _app_code(secret, clock)) == OK
    assert _status(here)["verified"] is True


def test_a_code_works_once_and_only_near_its_time(browser, clock):
    here, there = browser(), browser()
    secret, _ = _set_up(here, clock)
    assert _verify(there, _app_code(secret, clock)) == WRONG
    clock.advance(minutes=5)
    code = _app_code(secret, clock)
    clock.advance(seconds=30)
    assert _verify(here, code) == OK
    assert _verify(there, code) == WRONG
    late = _app_code(secret, clock)
    clock.advance(seconds=60)
    assert _verify(there, late) == WRONG


def test_wrong_codes_lock_and_keep_locking(browser, clock):
    here = browser()
    secret, codes = _set_up(here, clock)
    clock.advance(minutes=1)
    for _ in range(5):
        assert _verify(here, "nope") == WRONG
    assert _verify(here, _app_code(secret, clock)) == LOCKED
    assert _verify(here, codes[0]) == LOCKED
    clock.advance(minutes=15)
    assert _verify(here, "nope") == WRONG
    assert _verify(here, _app_code(secret, clock)) == LOCKED
    clock.advance(minutes=15)
    assert _verify(here, _app_code(secret, clock)) == OK
    assert _verify(here, "nope") == WRONG
    assert _verify(here, codes[0]) == OK


def test_a_recovery_code_works_once_and_is_reported(browser, clock):
    here, there = browser(), browser()
    _, codes = _set_up(here, clock)
    assert _verify(there, codes[0].lower().replace("-", " ")) == OK
    assert _status(there) == {"enabled": True, "verified": True, "recovery_codes_left": 9}
    assert "Codes left: 9" in mailer.outbox[-1].body
    assert _verify(there, codes[0]) == WRONG


def test_new_recovery_codes_need_a_fresh_code_and_replace_the_old(browser, clock):
    here, there = browser(), browser()
    _, old = _set_up(here, clock)
    assert there.post(f"{BASE}/recovery-codes").json()["detail"] == "second_factor_required"
    new = here.post(f"{BASE}/recovery-codes").json()["recovery_codes"]
    assert len(new) == 10
    assert _verify(there, old[0]) == WRONG
    assert _verify(there, new[0]) == OK


def test_only_a_fresh_browser_changes_the_app(browser, clock):
    here, there = browser(), browser()
    old_secret, old_codes = _set_up(here, clock)
    for path, body in [("/setup", None), ("/setup/email", {"code": "1"}), ("/setup/app", {"code": "1"})]:
        refused = there.post(BASE + path, json=body)
        assert (refused.status_code, refused.json()["detail"]) == (403, "second_factor_required")

    assert _verify(there, old_codes[0]) == OK
    new_secret = _begin(here)
    clock.advance(minutes=1)
    # Until the new app is confirmed, the old one is the one that counts.
    assert _verify(there, _app_code(old_secret, clock)) == OK
    done = here.post(f"{BASE}/setup/app", json={"code": _app_code(new_secret, clock)})
    assert done.status_code == 200
    assert _status(there)["verified"] is False
    clock.advance(minutes=1)
    assert _verify(there, _app_code(old_secret, clock)) == WRONG
    assert _verify(there, old_codes[1]) == WRONG
    assert _verify(there, _app_code(new_secret, clock)) == OK


def test_the_email_code_is_needed_and_expires(browser, clock):
    here = browser()
    assert here.post(f"{BASE}/setup/app", json={"code": "123456"}).json()["detail"] == "setup_expired"
    here.post(f"{BASE}/setup")
    code = _mailed_code()
    assert here.post(f"{BASE}/setup/app", json={"code": code}).json()["detail"] == "setup_expired"
    clock.advance(minutes=15)
    assert here.post(f"{BASE}/setup/email", json={"code": code}).json()["detail"] == "setup_expired"


def test_guessing_the_email_code_ends_the_setup(browser):
    here = browser()
    here.post(f"{BASE}/setup")
    code = _mailed_code()
    for _ in range(5):
        assert here.post(f"{BASE}/setup/email", json={"code": "x"}).json()["detail"] == "code_invalid"
    assert here.post(f"{BASE}/setup/email", json={"code": code}).json()["detail"] == "setup_expired"


def test_the_number_of_emails_is_limited(browser):
    here = browser()
    assert [here.post(f"{BASE}/setup").status_code for _ in range(6)] == [202] * 5 + [429]


def test_an_unverified_email_cannot_set_up(browser, user, db_session):
    user.email_verified_at = None
    db_session.commit()
    refused = browser().post(f"{BASE}/setup")
    assert (refused.status_code, refused.json()["detail"]) == (403, "email_not_verified")
    assert not mailer.outbox


@pytest.mark.parametrize("key", ["", "not a key"])
def test_without_a_key_nothing_can_be_set_up(browser, monkeypatch, key):
    monkeypatch.setattr(get_settings(), "second_factor_key", key)
    refused = browser().post(f"{BASE}/setup")
    assert (refused.status_code, refused.json()["detail"]) == (503, "second_factor_unavailable")
    assert not mailer.outbox


def test_a_failing_notice_does_not_lose_the_recovery_codes(browser, clock, monkeypatch):
    here = browser()
    secret = _begin(here)

    def fail(*_):
        raise RuntimeError("mail is down")

    monkeypatch.setattr(second_factor, "send_email", fail)
    done = here.post(f"{BASE}/setup/app", json={"code": _app_code(secret, clock)})
    assert len(done.json()["recovery_codes"]) == 10


def test_a_new_password_keeps_the_second_factor(browser, clock, db_session, user):
    secret, _ = _set_up(browser(), clock)
    request_password_reset(db_session, user.email)
    token = re.search(r"#token=(\S+)", mailer.outbox[-1].body)[1]
    confirm_password_reset(db_session, token, "a new long password")
    clock.advance(minutes=1)
    here = browser()
    assert _status(here)["enabled"] is True
    assert _status(here)["verified"] is False
    assert _verify(here, _app_code(secret, clock)) == OK


def test_a_test_header_is_not_a_session(client):
    assert client.get(BASE, headers={"X-Test-Uid": "someone"}).status_code == 401


def test_the_command_line_resets_a_lost_second_factor(
    browser, clock, db_session, monkeypatch, capsys
):
    here = browser()
    _set_up(here, clock)
    monkeypatch.setattr(cli, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(db_session, "close", lambda: None)
    assert cli.main(["reset-second-factor", "Seller@example.com"]) == 0
    assert capsys.readouterr().out.endswith("Removed the second factor of s***@example.com.\n")
    assert here.get(BASE).status_code == 401
    assert _status(browser()) == {"enabled": False, "verified": False, "recovery_codes_left": 0}
    assert db_session.query(UserSession).filter(UserSession.revoked_at.is_(None)).count() == 1
    assert "removed" in mailer.outbox[-1].body
    assert cli.main(["reset-second-factor", "seller@example.com"]) == 1
    assert cli.main(["reset-second-factor", "nobody@example.com"]) == 1
