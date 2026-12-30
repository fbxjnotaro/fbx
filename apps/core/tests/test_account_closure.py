"""Closing an account cannot be undone, so these tests run on SQLite and, in CI, on Postgres too."""

import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
import stripe
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.pool import StaticPool

from conftest import POSTGRES_URL
from fake_stripe import WEBHOOK_SECRET, FakeStripe, sign
from fbx_platform import account_closure, account_closure_mail, mailer, plus_billing, rate_limit
from fbx_platform.auth import start_session
from fbx_platform.config import get_settings
from fbx_platform.database import Base
from fbx_platform.models import (
    AccountClosure,
    Business,
    BusinessJoinRequest,
    BusinessMembership,
    BusinessSubscription,
    ClosedAccount,
    ConnectSeller,
    EmailVerification,
    Event,
    EventPayment,
    EventTranslation,
    GoogleIdentity,
    GoogleLogin,
    MembershipStatus,
    PasswordReset,
    PlatformSubscription,
    PlatformSubscriptionKind,
    PlusNotice,
    PlusSubscription,
    RecoveryCode,
    SecondFactor,
    SecondFactorSetup,
    TranslationStatus,
    User,
    UserProfile,
    UserRole,
    UserStatus,
)

BASE = "/v1/auth/account-closure"
SOON = datetime.now(timezone.utc) + timedelta(days=3)


@pytest.fixture(params=["sqlite", "postgres"])
def db_engine(request):
    if request.param == "sqlite":
        engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        event.listen(engine, "connect", lambda raw, _: raw.execute("PRAGMA foreign_keys=ON"))
        Base.metadata.create_all(engine)
        yield engine
        engine.dispose()
        return
    if not POSTGRES_URL.startswith("postgresql"):
        pytest.skip("needs a Postgres in DATABASE_URL")
    schema = f"test_{uuid4().hex}"
    admin = create_engine(POSTGRES_URL)
    with admin.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {schema}"))
    engine = create_engine(POSTGRES_URL, connect_args={"options": f"-csearch_path={schema}"})
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()
    with admin.begin() as connection:
        connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))
    admin.dispose()


@pytest.fixture(autouse=True)
def _clean():
    mailer.outbox.clear()
    rate_limit._limiter._hits.clear()


@pytest.fixture()
def fake_stripe(monkeypatch):
    fake = FakeStripe()
    monkeypatch.setattr(stripe, "api_base", fake.serve())
    for name, value in {
        "plus_enabled": True,
        "stripe_secret_key": "sk_test_fake",
        "stripe_publishable_key": "pk_test_fake",
        "stripe_webhook_secret": WEBHOOK_SECRET,
        "stripe_plus_month_price_id": "price_month",
        "stripe_plus_year_price_id": "price_year",
    }.items():
        monkeypatch.setattr(get_settings(), name, value)
    monkeypatch.setattr(plus_billing, "MINIMUM_EVENTS", 0)
    yield fake
    fake.close()


def _person(db, name) -> str:
    """An account with a row in every table that only describes the person."""
    user = User(
        id=name,
        email=f"{name}@example.com",
        password_hash="x",
        display_name=name,
        photo_url="https://example.com/me.jpg",
        preferred_locale="de",
        email_verified_at=SOON,
    )
    db.add(user)
    db.flush()
    business = Business(owner_id=name, title=f"Shop of {name}", email=user.email)
    happening = Event(owner_id=name, name=f"Run of {name}", starts_at=SOON, ends_at=SOON)
    db.add_all([business, happening])
    db.flush()
    db.add_all(
        [
            UserProfile(user_id=name, interests=["run"], location="Jona"),
            SecondFactor(user_id=name, secret_encrypted="x", last_step=1, failed_attempts=0),
            SecondFactorSetup(user_id=name, failed_attempts=0, expires_at=SOON),
            RecoveryCode(user_id=name, code_hash=f"r-{name}"),
            EmailVerification(user_id=name, token_hash=f"v-{name}", expires_at=SOON),
            PasswordReset(user_id=name, token_hash=f"p-{name}", expires_at=SOON),
            GoogleIdentity(user_id=name, issuer="google", subject=f"sub-{name}"),
            GoogleLogin(
                state_hash=f"a-{name}", browser_hash="b", nonce="n", expires_at=SOON, email=user.email
            ),
            GoogleLogin(
                state_hash=f"b-{name}", browser_hash="b", nonce="n", expires_at=SOON, subject=f"sub-{name}"
            ),
            PlusNotice(key=f"new:{name}:event-1"),
            EventTranslation(
                event_id=happening.id, locale="de", title="Lauf", translation_status=TranslationStatus.human
            ),
        ]
    )
    db.commit()
    return name


def _browser(client, db, name) -> TestClient:
    browser = TestClient(client.app)
    token = start_session(db, db.get(User, name))
    db.commit()
    browser.cookies.set(get_settings().session_cookie_name, token)
    return browser


def _code() -> str:
    return re.search(r"\b\d{6}\b", mailer.outbox[-1].body)[0]


def _close(browser, locale="en"):
    asked = browser.post(BASE, json={"locale": locale})
    assert asked.status_code == 202, asked.text
    return browser.post(f"{BASE}/confirm", json={"code": _code(), "locale": locale})


def _snapshot(db) -> dict[str, list[tuple]]:
    db.expire_all()
    return {
        table.name: sorted((tuple(map(str, row)) for row in db.execute(table.select())))
        for table in Base.metadata.sorted_tables
        if table.name != "closed_accounts"  # Keeps the bare id on purpose, tested below.
    }


def _rows_naming(db, name) -> dict[str, list[tuple]]:
    found = {
        table: [row for row in rows if any(name in value for value in row)]
        for table, rows in _snapshot(db).items()
    }
    return {table: rows for table, rows in found.items() if rows}


def _subscribe(client, browser, fake) -> str:
    answer = browser.post("/v1/plus/checkout", json={"interval": "year"})
    assert answer.status_code == 200, answer.text
    fake.confirm(answer.json()["client_secret"])
    _deliver(client, fake)
    return next(reversed(fake.subscriptions))


def _deliver(client, fake):
    events, fake.events = fake.events, []
    for item in events:
        payload, headers = sign(item)
        answer = client.post("/v1/webhooks/stripe", content=payload, headers=headers)
        assert answer.status_code == 200, answer.text


def test_deletes_everything_of_the_account_and_nothing_of_anyone_else(client, db_session):
    # `ann_` as a LIKE pattern, or as a prefix, would also match the others.
    for name in ("annxb", "ann_bert"):
        _person(db_session, name)
    others = _snapshot(db_session)
    _person(db_session, "ann_b")
    browser = _browser(client, db_session, "ann_b")

    answer = _close(browser)

    assert answer.status_code == 204, answer.text
    assert _snapshot(db_session) == others
    assert "Max-Age=0" in answer.headers["set-cookie"]


def test_every_browser_is_signed_out_and_the_address_is_free_again(client, db_session):
    _person(db_session, "ann")
    first, second = _browser(client, db_session, "ann"), _browser(client, db_session, "ann")
    assert _close(first).status_code == 204
    assert first.get("/v1/me").status_code == second.get("/v1/me").status_code == 401
    assert second.post(BASE, json={}).status_code == 401
    assert client.post(
        "/v1/auth/register", json={"email": "ann@example.com", "password": "a long new password"}
    ).status_code == 202
    assert db_session.scalar(select(User.id).where(User.email == "ann@example.com")) != "ann"


def test_only_the_code_of_this_account_works(client, db_session):
    for name in ("ann", "bob"):
        _person(db_session, name)
    ann, bob = _browser(client, db_session, "ann"), _browser(client, db_session, "bob")
    assert ann.post(BASE, json={}).status_code == 202
    anns_code = _code()

    assert bob.post(f"{BASE}/confirm", json={"code": anns_code}).json()["detail"] == "code_expired"
    assert bob.post(BASE, json={}).status_code == 202
    if _code() != anns_code:
        assert bob.post(f"{BASE}/confirm", json={"code": anns_code}).json()["detail"] == "code_invalid"
    # Nothing in the request can name another account.
    answer = ann.post(
        f"{BASE}/confirm?user_id=bob", json={"code": anns_code, "user_id": "bob", "email": "bob@example.com"}
    )
    assert answer.status_code == 204
    assert db_session.scalars(select(User.id)).all() == ["bob"]


def test_needs_a_real_session_not_the_test_header(client, db_session):
    _person(db_session, "ann")
    headers = {"X-Test-Uid": "ann"}
    assert client.get(BASE, headers=headers).status_code == 401
    assert client.post(BASE, json={}, headers=headers).status_code == 401
    assert client.post(f"{BASE}/confirm", json={"code": "1"}, headers=headers).status_code == 401


def test_wrong_and_old_codes_delete_nothing(client, db_session):
    _person(db_session, "ann")
    browser = _browser(client, db_session, "ann")
    confirm = lambda code: browser.post(f"{BASE}/confirm", json={"code": code})  # noqa: E731
    assert confirm("123456").json()["detail"] == "code_expired"

    browser.post(BASE, json={})
    right = _code()
    wrong = "000000" if right != "000000" else "111111"
    for _ in range(account_closure.MAX_FAILED_ATTEMPTS):
        assert confirm(wrong).json()["detail"] == "code_invalid"
    assert confirm(right).json()["detail"] == "code_expired"

    browser.post(BASE, json={})
    db_session.get(AccountClosure, "ann").expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()
    assert confirm(_code()).json()["detail"] == "code_expired"
    assert db_session.get(User, "ann").email == "ann@example.com"


def test_limits_the_emails(client, db_session):
    name = _person(db_session, f"ann{uuid4().hex}")
    browser = _browser(client, db_session, name)
    answers = [browser.post(BASE, json={}).status_code for _ in range(account_closure.EMAILS_PER_HOUR + 1)]
    assert answers == [202] * account_closure.EMAILS_PER_HOUR + [429]


def test_plus_ends_at_stripe_and_only_the_payment_record_stays(client, db_session, fake_stripe):
    for name in ("ann", "bob"):
        _person(db_session, name)
    ann, bob = _browser(client, db_session, "ann"), _browser(client, db_session, "bob")
    anns, bobs = _subscribe(client, ann, fake_stripe), _subscribe(client, bob, fake_stripe)
    preview = ann.get(BASE).json()
    assert (preview["plus"], preview["events"], preview["blocked_by"]) == (True, 1, None)
    assert preview["plus_paid_until"] is not None
    customer = db_session.get(User, "ann").plus_customer_id

    assert _close(ann).status_code == 204

    assert fake_stripe.subscriptions[anns]["status"] == "canceled"
    assert fake_stripe.customers[customer] == {"id": customer, "object": "customer", "deleted": True}
    assert fake_stripe.subscriptions[bobs]["status"] == "active"
    rows = _rows_naming(db_session, "ann")
    assert set(rows) == {"users", "plus_subscriptions"}
    user = db_session.get(User, "ann")
    assert user.status == UserStatus.deleted and user.role == UserRole.common
    assert [
        user.email, user.password_hash, user.display_name, user.photo_url, user.preferred_locale
    ] == [None] * 5
    last = mailer.outbox[-1]
    assert last.to == "ann@example.com" and "will not be charged" in last.body and "10 years" in last.body

    # Stripe reports the end later. That neither fails nor writes to anyone.
    sent = len(mailer.outbox)
    _deliver(client, fake_stripe)
    assert len(mailer.outbox) == sent
    db_session.expire_all()
    assert db_session.get(PlusSubscription, anns).status == "canceled"
    assert db_session.get(PlusSubscription, bobs).status == "active"
    assert bob.get("/v1/plus/me").json()["active"] is True


def test_an_unpaid_renewal_and_a_half_finished_checkout_end_too(client, db_session, fake_stripe):
    for name in ("ann", "bob"):
        _person(db_session, name)
    ann, bob = _browser(client, db_session, "ann"), _browser(client, db_session, "bob")
    unpaid = _subscribe(client, ann, fake_stripe)
    fake_stripe.renew(unpaid, declined=True)
    _deliver(client, fake_stripe)
    assert bob.post("/v1/plus/checkout", json={"interval": "month"}).status_code == 200
    open_checkout = next(reversed(fake_stripe.subscriptions))
    _deliver(client, fake_stripe)

    assert _close(ann).status_code == _close(bob).status_code == 204

    assert fake_stripe.subscriptions[unpaid]["status"] == "canceled"
    assert fake_stripe.subscriptions[open_checkout]["status"] == "incomplete_expired"
    # Bob never paid, so nothing has to be kept.
    assert _rows_naming(db_session, "bob") == {}


def test_a_plan_stripe_has_but_fbx_not_yet_is_ended(client, db_session, fake_stripe):
    _person(db_session, "ann")
    ann = _browser(client, db_session, "ann")
    secret = ann.post("/v1/plus/checkout", json={"interval": "month"}).json()["client_secret"]
    fake_stripe.confirm(secret)
    assert _close(ann).status_code == 204
    assert next(iter(fake_stripe.subscriptions.values()))["status"] == "canceled"
    _deliver(client, fake_stripe)
    assert _rows_naming(db_session, "ann") == {}


@pytest.mark.parametrize("fails", ["Subscription.cancel", "Customer.delete"])
def test_when_stripe_fails_nothing_is_deleted_and_the_code_works_again(
    client, db_session, fake_stripe, monkeypatch, fails
):
    _person(db_session, "ann")
    ann = _browser(client, db_session, "ann")
    _subscribe(client, ann, fake_stripe)
    ann.post(BASE, json={})
    code = _code()
    before = _snapshot(db_session)
    resource, method = fails.split(".")

    def refuse(*_args, **_kwargs):
        raise stripe.APIConnectionError("Stripe is down")

    with monkeypatch.context() as patch:
        patch.setattr(getattr(stripe, resource), method, refuse)
        assert ann.post(f"{BASE}/confirm", json={"code": code}).status_code == 502
        db_session.rollback()  # what the end of a real request does
    assert _snapshot(db_session) == before
    assert ann.post(f"{BASE}/confirm", json={"code": code}).status_code == 204


def test_refuses_when_the_plan_cannot_be_checked(client, db_session, fake_stripe, monkeypatch):
    _person(db_session, "ann")
    ann = _browser(client, db_session, "ann")
    _subscribe(client, ann, fake_stripe)
    # The keys were changed: Stripe does not know this customer.
    known, fake_stripe.customers = fake_stripe.customers, {}
    assert _close(ann).status_code == 503
    db_session.rollback()
    fake_stripe.customers = known
    monkeypatch.setattr(get_settings(), "stripe_secret_key", "")
    monkeypatch.setattr(get_settings(), "simulate_payments", False)
    assert _close(ann).status_code == 503
    db_session.rollback()
    assert db_session.get(User, "ann").email == "ann@example.com"


def test_a_checkout_that_waited_for_the_closure_does_not_start(client, db_session, fake_stripe):
    _person(db_session, "ann")
    user = db_session.get(User, "ann")
    user.status = UserStatus.deleted
    db_session.commit()
    with pytest.raises(Exception) as refused:
        plus_billing.start_checkout(db_session, user, "month")
    assert refused.value.status_code == 401
    assert fake_stripe.subscriptions == {}


def _in_use(db, kind):
    business = db.scalar(select(Business).where(Business.owner_id == "ann"))
    if kind == "admin":
        db.get(User, "ann").role = UserRole.admin
    elif kind == "seller":
        db.add(
            ConnectSeller(
                business_id=business.id,
                stripe_account_id="acct_1",
                card_payments_status="active",
                transfers_status="active",
            )
        )
    elif kind == "old_connect":
        business.stripe_connect_account_id = "acct_2"
    elif kind == "business_plan":
        db.add(BusinessSubscription(business_id=business.id))
    elif kind == "member":
        db.add(BusinessMembership(business_id=business.id, member_user_id="bob"))
    elif kind == "sold_ticket":
        db.add(_ticket(business, buyer="bob"))
    elif kind == "own_membership":
        bobs = db.scalar(select(Business).where(Business.owner_id == "bob"))
        db.add(
            BusinessMembership(
                business_id=bobs.id,
                member_user_id="ann",
                stripe_subscription_id="sub_1",
                status=MembershipStatus.active,
            )
        )
    db.commit()


def _ticket(business, buyer):
    return EventPayment(
        event_id="event-1",
        business_id=business.id,
        buyer_id=buyer,
        owner_id=business.owner_id,
        list_price_cents=1000,
        fee_cents=80,
        customer_total_cents=1000,
        stripe_session_id="cs_1",
    )


@pytest.mark.parametrize(
    ("kind", "reason"),
    [
        ("admin", "admin"),
        ("seller", "business"),
        ("old_connect", "business"),
        ("business_plan", "business"),
        ("member", "business"),
        ("sold_ticket", "business"),
        ("own_membership", "membership"),
    ],
)
def test_accounts_others_depend_on_are_not_closed_here(client, db_session, kind, reason):
    for name in ("ann", "bob"):
        _person(db_session, name)
    ann = _browser(client, db_session, "ann")
    ann.post(BASE, json={})
    code = _code()
    _in_use(db_session, kind)
    before = _snapshot(db_session)

    assert ann.get(BASE).json()["blocked_by"] == reason
    for answer in (ann.post(BASE, json={}), ann.post(f"{BASE}/confirm", json={"code": code})):
        assert (answer.status_code, answer.json()["detail"]) == (409, f"closure_blocked_{reason}")
    assert _snapshot(db_session) == before


def test_old_payment_records_stay_without_the_person(client, db_session):
    for name in ("ann", "bob"):
        _person(db_session, name)
    bobs = db_session.scalar(select(Business).where(Business.owner_id == "bob"))
    db_session.add_all(
        [
            _ticket(bobs, buyer="ann"),
            PlatformSubscription(
                user_id="ann", kind=PlatformSubscriptionKind.partner, stripe_subscription_id="sub_2"
            ),
            BusinessMembership(
                business_id=bobs.id,
                member_user_id="ann",
                external_email="ann@example.com",
                stripe_subscription_id="sub_3",
                status=MembershipStatus.canceled,
            ),
            BusinessJoinRequest(business_id=bobs.id, user_id="ann"),
        ]
    )
    db_session.commit()
    assert _close(_browser(client, db_session, "ann")).status_code == 204
    rows = _rows_naming(db_session, "ann")
    assert set(rows) == {"users", "platform_subscriptions", "business_memberships", "event_payments"}
    assert "ann@example.com" not in str(rows)


def test_a_closed_account_is_not_in_the_admin_list(client, db_session):
    admin = {"X-Test-Uid": "boss", "X-Test-Email": "boss@example.com"}
    client.get("/v1/users/me", headers=admin)
    db_session.get(User, "boss").role = UserRole.admin
    db_session.add(User(id="gone", status=UserStatus.deleted))
    db_session.commit()
    assert [user["id"] for user in client.get("/v1/admin/users", headers=admin).json()] == ["boss"]


@pytest.mark.parametrize("locale", ["en", "de", "fr", "it", "es"])
def test_emails_in_the_language_of_the_page(client, db_session, locale):
    name = _person(db_session, "ann")
    assert _close(_browser(client, db_session, name), locale).status_code == 204
    texts = account_closure_mail._TEXTS[locale]
    code, done = list(mailer.outbox)[-2:]
    assert (code.subject, done.subject) == (texts.code_subject, texts.done_subject)
    assert f'<html lang="{locale}">' in done.html
    for email in (code, done):
        assert email.to == "ann@example.com"
        assert not re.search(r"[{}]|\+41|8645|Oberwies", email.body)


def test_a_failing_last_email_does_not_undo_the_closure(client, db_session, monkeypatch):
    _person(db_session, "ann")
    ann = _browser(client, db_session, "ann")
    ann.post(BASE, json={})
    monkeypatch.setattr(account_closure_mail, "send_email", lambda *_: 1 / 0)
    assert ann.post(f"{BASE}/confirm", json={"code": _code()}).status_code == 204
    assert db_session.scalars(select(User.id)).all() == []


def test_every_table_about_a_user_has_a_rule():
    """A new table that points to users fails here until `_erase` and the concept page cover it."""
    decided = {model.__tablename__ for model in account_closure._PERSONAL} | {
        "events",
        "businesses",
        "platform_subscriptions",
        "plus_subscriptions",
        "business_memberships",
        "orders",
    }
    pointing = {
        table.name
        for table in Base.metadata.sorted_tables
        if any(key.column.table.name == "users" for key in table.foreign_keys)
    }
    assert pointing == decided
    # These hold a user id without a foreign key.
    loose = {
        f"{table.name}.{column.name}"
        for table in Base.metadata.sorted_tables
        for column in table.columns
        if column.name in ("user_id", "owner_id", "buyer_id", "member_user_id") and not column.foreign_keys
    }
    assert loose == {"event_payments.buyer_id", "event_payments.owner_id", "closed_accounts.user_id"}


def test_closing_remembers_only_the_id_and_forgets_old_ones(client, db_session):
    long_ago = datetime.now(timezone.utc) - timedelta(days=account_closure.REMEMBER_DAYS + 1)
    db_session.add(ClosedAccount(user_id="old", closed_at=long_ago))
    _person(db_session, "ann")
    assert _close(_browser(client, db_session, "ann")).status_code == 204
    assert db_session.scalars(select(ClosedAccount.user_id)).all() == ["ann"]


def test_accounts_a_restored_backup_brings_back_are_erased_again(client, db_session):
    _person(db_session, "bob")
    others = _snapshot(db_session)
    _person(db_session, "ann")

    # "gone" was deleted before the backup was made, so it is not in it.
    assert account_closure.erase_again(db_session, ["ann", "gone"]) == (1, [])
    assert _snapshot(db_session) == others
    assert set(db_session.scalars(select(ClosedAccount.user_id))) == {"ann", "gone"}
    assert account_closure.erase_again(db_session, ["ann", "gone"]) == (0, [])
    assert not mailer.outbox


def test_erasing_again_ends_a_restored_plan_and_leaves_what_others_need(client, db_session):
    for name in ("ann", "bob", "carl"):
        _person(db_session, name)
    db_session.add(PlusSubscription(stripe_subscription_id="sub_9", user_id="carl", interval="year", status="active"))
    _in_use(db_session, "member")

    assert account_closure.erase_again(db_session, ["ann", "carl"]) == (1, ["ann"])
    assert db_session.get(User, "ann").email == "ann@example.com"
    assert set(_rows_naming(db_session, "carl")) == {"users", "plus_subscriptions"}
    assert db_session.get(PlusSubscription, "sub_9").status == "canceled"
