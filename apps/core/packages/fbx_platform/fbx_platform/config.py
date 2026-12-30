import logging
from functools import lru_cache

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://fbx:fbx@localhost:5432/fbx"
    cors_origins: str = "http://localhost:3000,http://localhost:8080"
    # Base URL of the web app, used to build links in account e-mails.
    public_web_url: str = "http://localhost:3000"
    session_cookie_name: str = "fbx_session"
    session_cookie_secure: bool = True
    session_absolute_hours: int = 12
    session_idle_minutes: int = 120
    email_verification_valid_hours: int = 48
    password_reset_valid_minutes: int = 60
    # Resend outbound mail (optional). Missing key → console/outbox only (local/dev).
    resend_api_key: str | None = None
    email_from: str | None = None
    email_reply_to: str | None = None
    auth_allow_test_header: bool = False
    # Seconds between archive passes for published events whose end is past.
    # 0 disables the in-process schedule (tests). The CLI still runs once.
    event_archive_interval_seconds: int = 300
    # Off: nobody can buy fbx Plus and everyone sees the free food and drink.
    plus_enabled: bool = False
    # Seconds between e-mails to fbx Plus members about new events with free food or drink.
    # 0 disables the in-process schedule.
    plus_digest_interval_seconds: int = 3600
    # Private config for `python -m fbx_platform.cli provision-ceo`. Never commit real values.
    ceo_email: str = Field(default="", validation_alias=AliasChoices("FBX_CEO_EMAIL", "ceo_email"))
    ceo_password: str = Field(
        default="", validation_alias=AliasChoices("FBX_CEO_PASSWORD", "ceo_password")
    )
    google_client_id: str = ""
    google_client_secret: str = ""
    google_attempt_valid_minutes: int = 10
    google_ticket_valid_minutes: int = 30
    # Encrypts the authenticator app secrets of sellers. Empty: nobody can use the seller area.
    second_factor_key: str = ""
    second_factor_valid_minutes: int = 30
    auth_rate_limit: int = 30
    auth_rate_limit_window_seconds: int = 60
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    # Public Nominatim: identify the app, stay near 1 req/s, cache in process.
    nominatim_url: str = "https://nominatim.openstreetmap.org"
    nominatim_user_agent: str = "fbx-core/0.1 (https://github.com/fbxjnotaro/fbx)"
    nominatim_min_interval_seconds: float = 1.0
    # Local and tests only: without a Stripe key, the older checkouts count as paid.
    simulate_payments: bool = False
    stripe_secret_key: str | None = None
    stripe_publishable_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_connect_webhook_secret: str | None = None
    stripe_partner_price_id: str | None = None
    stripe_business_price_id: str | None = None
    stripe_plus_month_price_id: str | None = None
    stripe_plus_year_price_id: str | None = None
    stripe_success_url: str = (
        "http://localhost:8080/profile/subscriptions"
        "?checkout=success&session_id={CHECKOUT_SESSION_ID}"
    )
    stripe_cancel_url: str = "http://localhost:8080/profile/subscriptions?checkout=cancel"
    stripe_checkout_return_url: str = (
        "http://localhost:8080/profile/subscriptions?checkout=complete"
    )
    stripe_plan_return_url: str = "http://localhost:8080/memberships?checkout=complete"
    stripe_connect_return_url: str = "http://localhost:8080/profile/subscriptions?connect=return"
    stripe_connect_refresh_url: str = "http://localhost:8080/profile/subscriptions?connect=refresh"
    stripe_connect_application_fee_percent: float = 10.0
    stripe_partner_event_fee_percent: float = 8.0
    # The least a seller may give fbx. The seller chooses the rate per event.
    ticket_commission_bps: int = 1000
    ticket_order_sweep_interval_seconds: int = 300
    ticket_payout_interval_seconds: int = 3600

    @field_validator("stripe_publishable_key")
    @classmethod
    def _only_a_publishable_key(cls, value: str | None) -> str | None:
        """Every visitor can read this one, so a secret key put here by mistake must not get out."""
        value = (value or "").strip()
        if value and not value.startswith("pk_"):
            logger.error("STRIPE_PUBLISHABLE_KEY does not start with pk_, so it is ignored")
        return value if value.startswith("pk_") else None

    @field_validator("stripe_webhook_secret", "stripe_connect_webhook_secret")
    @classmethod
    def _not_the_example_secret(cls, value: str | None) -> str | None:
        """The example is public, so anyone could sign events with it. Without a secret, all are refused."""
        if value and value.strip() == "whsec_your_webhook_secret":
            logger.error("The Stripe webhook secret is the one from .env.example, so it is ignored")
            return None
        return value

    @property
    def stripe_enabled(self) -> bool:
        return bool(self.stripe_secret_key)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
