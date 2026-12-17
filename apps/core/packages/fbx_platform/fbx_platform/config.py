from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://fbx:fbx@localhost:5432/fbx"
    firebase_project_id: str = "fbxfirebase"
    google_application_credentials: str | None = None
    cors_origins: str = "http://localhost:3000,http://localhost:8080"
    auth_allow_test_header: bool = False
    auth_custom_token_rate_limit: int = 30
    auth_rate_limit_window_seconds: int = 60
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    stripe_secret_key: str | None = None
    stripe_publishable_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_partner_price_id: str | None = None
    stripe_business_price_id: str | None = None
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
    stripe_api_version: str = "2025-12-15.clover"
    stripe_connect_application_fee_percent: float = 10.0
    stripe_partner_event_fee_percent: float = 8.0
    stripe_event_checkout_return_url: str = (
        "http://localhost:8080/dashboard?event_checkout=complete"
    )

    @property
    def stripe_enabled(self) -> bool:
        return bool(self.stripe_secret_key)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
