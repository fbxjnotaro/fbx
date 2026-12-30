import os
import sys
from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# CI gives a real Postgres here. Most tests run on SQLite, a few use both.
POSTGRES_URL = os.environ.get("DATABASE_URL", "")
# Must set before app imports settings
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["AUTH_ALLOW_TEST_HEADER"] = "true"
os.environ["EVENT_ARCHIVE_INTERVAL_SECONDS"] = "0"
os.environ["PLUS_DIGEST_INTERVAL_SECONDS"] = "0"
os.environ["TICKET_ORDER_SWEEP_INTERVAL_SECONDS"] = "0"
os.environ["TICKET_PAYOUT_INTERVAL_SECONDS"] = "0"
os.environ["AUTH_RATE_LIMIT"] = "100000"
# The test client talks plain http, where a Secure cookie would never be sent back.
os.environ["SESSION_COOKIE_SECURE"] = "false"
os.environ["STRIPE_SECRET_KEY"] = ""
os.environ["SIMULATE_PAYMENTS"] = "true"
os.environ["NOMINATIM_MIN_INTERVAL_SECONDS"] = "0"
# Console/outbox mailer unless a test opts into Resend.
os.environ.pop("RESEND_API_KEY", None)
os.environ.pop("EMAIL_FROM", None)
os.environ.pop("EMAIL_REPLY_TO", None)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "packages" / "fbx_platform"))

from fbx_platform.config import Settings, get_settings  # noqa: E402

# A developer's .env holds real keys. Reading it here would send real e-mail from the tests.
Settings.model_config["env_file"] = None

from fbx_platform.database import Base, get_db  # noqa: E402
from fbx_platform.geocode import reset_geocode_state  # noqa: E402
from apps.fbx_api.main import app  # noqa: E402
from fake_stripe import WEBHOOK_SECRET, sign  # noqa: E402

get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _isolate_geocoder(monkeypatch):
    """Keep Core tests off the public Nominatim service."""
    reset_geocode_state()

    def _blocked(*_args, **_kwargs):
        raise OSError("Nominatim is disabled in tests")

    monkeypatch.setattr("fbx_platform.geocode._urlopen", _blocked)
    yield
    reset_geocode_state()


@pytest.fixture()
def db_engine():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session(db_engine) -> Generator[Session, None, None]:
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def post_webhook(client: TestClient, monkeypatch):
    monkeypatch.setattr(get_settings(), "stripe_webhook_secret", WEBHOOK_SECRET)

    def post(event: dict):
        payload, headers = sign({"id": f"evt_{uuid4().hex}", **event})
        return client.post("/v1/webhooks/stripe", content=payload, headers=headers)

    return post


@pytest.fixture()
def partner_headers() -> dict[str, str]:
    return {
        "X-Test-Uid": "partner-test-uid",
        "X-Test-Email": "partner@example.com",
        "X-Test-Name": "Partner User",
    }
