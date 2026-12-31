import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from fbx_platform.database import Base

MAX_BUSINESSES_PER_PARTNER = 3
MAX_PLANS_PER_BUSINESS = 3


class UserRole(str, enum.Enum):
    common = "common"
    partner = "partner"
    admin = "admin"


class UserStatus(str, enum.Enum):
    active = "active"
    disabled = "disabled"
    # Closed by its owner. Only the row that payment records point to is left, without personal data.
    deleted = "deleted"


class SubscriptionStatus(str, enum.Enum):
    active = "active"
    canceled = "canceled"
    past_due = "past_due"
    incomplete = "incomplete"
    trialing = "trialing"


class PlatformSubscriptionKind(str, enum.Enum):
    partner = "partner"


class JoinRequestStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"


class MembershipStatus(str, enum.Enum):
    active = "active"
    canceled = "canceled"
    pending = "pending"


class EventFeeDisplayMode(str, enum.Enum):
    included = "included"
    on_top = "on_top"


class EventPaymentStatus(str, enum.Enum):
    paid = "paid"
    refunded = "refunded"


class EventStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    archived = "archived"
    pending_outreach = "pending_outreach"


class EventKind(str, enum.Enum):
    sport = "sport"
    fitness = "fitness"
    wellness = "wellness"
    community = "community"


class EventSource(str, enum.Enum):
    user = "user"
    imported = "imported"
    partner_feed = "partner_feed"


class MediaPlatform(str, enum.Enum):
    instagram = "instagram"
    facebook = "facebook"
    youtube = "youtube"


class MediaStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    # Refused, or hidden after it was approved.
    rejected = "rejected"


class ReportReason(str, enum.Enum):
    sexual = "sexual"
    sexist = "sexist"
    wrong = "wrong"
    other = "other"


class TicketMode(str, enum.Enum):
    """How people get into the event. Null: the organizer offers nothing on fbx."""

    # By card on fbx. fbx keeps its commission and pays the seller out after the event.
    fbx = "fbx"
    # Straight to the organizer, with the organizer's own TWINT payment link.
    twint = "twint"
    # Reserved on fbx, paid at the door if it costs anything.
    on_site = "on_site"
    # On the organizer's own ticket shop.
    external = "external"


class TranslationStatus(str, enum.Enum):
    source = "source"
    machine = "machine"
    human = "human"


def _string_enum(enum_cls: type[enum.Enum], name: str) -> Enum:
    """VARCHAR-backed enum: adding a value later needs no ALTER TYPE."""
    return Enum(
        enum_cls,
        name=name,
        values_callable=lambda x: [e.value for e in x],
        native_enum=False,
        length=32,
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(128), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    # Normalized (trimmed, lower case) so login and sign-up find one account per address.
    email: Mapped[str | None] = mapped_column(String(320), nullable=True, unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[UserStatus] = mapped_column(
        _string_enum(UserStatus, "user_status"),
        default=UserStatus.active,
        server_default=UserStatus.active.value,
        nullable=False,
    )
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    photo_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
        ),
        default=UserRole.common,
        nullable=False,
    )
    preferred_locale: Mapped[str | None] = mapped_column(String(16), nullable=True)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Apart from stripe_customer_id: Stripe bills one currency per customer, and Partner is in USD.
    plus_customer_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    profile: Mapped["UserProfile"] = relationship(back_populates="user", uselist=False)
    events: Mapped[list["Event"]] = relationship(back_populates="owner")
    platform_subscriptions: Mapped[list["PlatformSubscription"]] = relationship(
        back_populates="user"
    )
    businesses: Mapped[list["Business"]] = relationship(back_populates="owner")
    memberships: Mapped[list["BusinessMembership"]] = relationship(
        back_populates="member_user",
        foreign_keys="BusinessMembership.member_user_id",
    )
    join_requests: Mapped[list["BusinessJoinRequest"]] = relationship(
        back_populates="user"
    )


class UserProfile(Base):
    __tablename__ = "user_profiles"

    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    interests: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    location: Mapped[str | None] = mapped_column(Text, nullable=True)
    location_latitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    location_longitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    capabilities: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    user: Mapped["User"] = relationship(back_populates="profile")


class UserSession(Base):
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # When this session last gave a second factor. The seller area asks again after a while.
    second_factor_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class SecondFactor(Base):
    """The authenticator app of a user. No row: second factor not set up."""

    __tablename__ = "second_factors"

    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    secret_encrypted: Mapped[str] = mapped_column(String(255), nullable=False)
    # Time step of the last accepted code, so that no code works twice.
    last_step: Mapped[int] = mapped_column(BigInteger, nullable=False)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class SecondFactorSetup(Base):
    """A set-up in progress. The app in use keeps working until the new one is confirmed."""

    __tablename__ = "second_factor_setups"

    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    # None once the code from the e-mail was entered; only then is there a secret.
    email_code_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    secret_encrypted: Mapped[str | None] = mapped_column(String(255), nullable=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RecoveryCode(Base):
    __tablename__ = "second_factor_recovery_codes"

    code_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AccountClosure(Base):
    """A closure waiting for the code from the e-mail. Nothing is deleted before it arrives."""

    __tablename__ = "account_closures"

    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ClosedAccount(Base):
    """Only the id of an account that is gone, so that a restored backup can delete it again."""

    __tablename__ = "closed_accounts"

    # No foreign key: the user row is usually deleted. First column: deploy/backup.sh reads it.
    user_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    closed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class GoogleIdentity(Base):
    __tablename__ = "google_identities"
    __table_args__ = (
        UniqueConstraint("issuer", "subject", name="google_identities_issuer_subject"),
        UniqueConstraint("user_id", name="google_identities_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    issuer: Mapped[str] = mapped_column(String(200), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class GoogleLogin(Base):
    __tablename__ = "google_logins"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    state_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    browser_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    code_verifier: Mapped[str | None] = mapped_column(String(128), nullable=True)
    nonce: Mapped[str] = mapped_column(String(64), nullable=False)
    locale: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    ticket_hash: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    ticket_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    issuer: Mapped[str | None] = mapped_column(String(200), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    email_trusted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class EmailVerification(Base):
    __tablename__ = "email_verifications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PasswordReset(Base):
    __tablename__ = "password_resets"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("owner_id", "external_id", name="uq_events_owner_external_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    location: Mapped[str] = mapped_column(Text, default="", nullable=False)
    latitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_all_day: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    price: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    member_limit: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    color: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recurrence_rule: Mapped[str] = mapped_column(Text, default="", nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    business_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="SET NULL"), nullable=True
    )
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    # Null: the price is unknown. 0 with free_entry: free.
    price_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="CHF", nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    free_entry: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    free_food: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    free_drink: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # What is free and on which conditions. Only fbx Plus, the owner and the Admin see it.
    free_offer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    plus_announced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    kind: Mapped[EventKind | None] = mapped_column(
        _string_enum(EventKind, "event_kind"), nullable=True
    )
    source: Mapped[EventSource] = mapped_column(
        _string_enum(EventSource, "event_source"), default=EventSource.user, nullable=False
    )
    source_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    organizer_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    status: Mapped[EventStatus] = mapped_column(
        _string_enum(EventStatus, "event_status"), default=EventStatus.draft, nullable=False
    )
    # Set when fbx archived the event because it ended. Its public page then stays up, while an
    # event that its owner archived disappears.
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_locale: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    listing_credits_spent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    commission_bps: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ticket_mode: Mapped[TicketMode | None] = mapped_column(
        _string_enum(TicketMode, "ticket_mode"), nullable=True
    )
    # The organizer's TWINT payment link, or the page of the ticket shop.
    ticket_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    # What fbx keeps of a ticket sold by card. Apart from commission_bps, which an import overwrites.
    ticket_commission_bps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # True: the visitor pays the commission on top of the price. False: it comes out of the price.
    ticket_fee_on_top: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    owner: Mapped["User"] = relationship(back_populates="events")
    translations: Mapped[list["EventTranslation"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    media: Mapped[list["EventMedia"]] = relationship(
        back_populates="event",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="EventMedia.position",
    )


class EventTranslation(Base):
    __tablename__ = "event_translations"

    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), primary_key=True
    )
    locale: Mapped[str] = mapped_column(String(8), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    translation_status: Mapped[TranslationStatus] = mapped_column(
        _string_enum(TranslationStatus, "translation_status"), nullable=False
    )

    event: Mapped["Event"] = relationship(back_populates="translations")


class EventMedia(Base):
    """A link to a public post elsewhere. Visitors see it only once the Admin approved it."""

    __tablename__ = "event_media"
    __table_args__ = (UniqueConstraint("event_id", "url", name="uq_event_media_event_url"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    platform: Mapped[MediaPlatform] = mapped_column(
        _string_enum(MediaPlatform, "media_platform"), nullable=False
    )
    embed_url: Mapped[str] = mapped_column(String(4096), nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[MediaStatus] = mapped_column(
        _string_enum(MediaStatus, "media_status"), default=MediaStatus.pending, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    event: Mapped["Event"] = relationship(back_populates="media")


class EventReport(Base):
    """A complaint about an event page. Says nothing about who sent it. Deleted once settled."""

    __tablename__ = "event_reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("events.id", ondelete="CASCADE"), index=True, nullable=False
    )
    reason: Mapped[ReportReason] = mapped_column(
        _string_enum(ReportReason, "report_reason"), nullable=False
    )
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    event: Mapped["Event"] = relationship()


class PlatformSubscription(Base):
    __tablename__ = "platform_subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    kind: Mapped[PlatformSubscriptionKind] = mapped_column(
        Enum(
            PlatformSubscriptionKind,
            name="platform_subscription_kind",
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
        ),
        nullable=False,
    )
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[SubscriptionStatus] = mapped_column(
        Enum(
            SubscriptionStatus,
            name="subscription_status",
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
        ),
        default=SubscriptionStatus.incomplete,
        nullable=False,
    )
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="platform_subscriptions")


class PlusSubscription(Base):
    """Mirror of a Stripe subscription. Only the signed webhook writes it."""

    __tablename__ = "plus_subscriptions"

    stripe_subscription_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancel_at_period_end: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class PlusNotice(Base):
    """One row per Plus e-mail already sent, so a repeated webhook or pass sends nothing."""

    __tablename__ = "plus_notices"

    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class StripeEvent(Base):
    """One row per webhook event already handled, so a repeat does nothing."""

    __tablename__ = "stripe_events"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Business(Base):
    __tablename__ = "businesses"
    __table_args__ = (
        CheckConstraint(
            "vat_rate_bps IS NULL OR (vat_rate_bps BETWEEN 0 AND 10000 AND uid IS NOT NULL"
            " AND legal_name IS NOT NULL AND street IS NOT NULL AND postal_code IS NOT NULL"
            " AND city IS NOT NULL)",
            name="ck_businesses_vat_details",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    bank_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    swift_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    iban: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    stripe_connect_account_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    connect_onboarding_complete: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    country: Mapped[str | None] = mapped_column(String(2), nullable=True)
    entity_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    connect_onboarding_mode: Mapped[str] = mapped_column(
        String(16), default="embedded", nullable=False
    )
    connect_wizard_step: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    event_fee_display_mode: Mapped[str] = mapped_column(
        String(16), default=EventFeeDisplayMode.included.value, nullable=False
    )
    legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    street: Mapped[str | None] = mapped_column(String(255), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(4), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    uid: Mapped[str | None] = mapped_column(String(15), nullable=True)
    vat_rate_bps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    owner: Mapped["User"] = relationship(back_populates="businesses")
    subscription: Mapped["BusinessSubscription | None"] = relationship(
        back_populates="business",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    plans: Mapped[list["BusinessSubscriptionPlan"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    memberships: Mapped[list["BusinessMembership"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    join_requests: Mapped[list["BusinessJoinRequest"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ConnectSeller(Base):
    """The Stripe account a business sells with, and the last state Stripe reported for it."""

    __tablename__ = "connect_sellers"

    # RESTRICT: the Stripe account can hold money, so the business may not vanish under it.
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="RESTRICT"), primary_key=True
    )
    stripe_account_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    card_payments_status: Mapped[str] = mapped_column(String(32), nullable=False)
    transfers_status: Mapped[str] = mapped_column(String(32), nullable=False)
    # Strictest deadline of what Stripe still asks for. None when it asks for nothing.
    requirements_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class BusinessSubscription(Base):
    __tablename__ = "business_subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[SubscriptionStatus] = mapped_column(
        Enum(
            SubscriptionStatus,
            name="subscription_status",
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
            create_constraint=False,
        ),
        default=SubscriptionStatus.incomplete,
        nullable=False,
    )
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    business: Mapped["Business"] = relationship(back_populates="subscription")


class BusinessSubscriptionPlan(Base):
    __tablename__ = "business_subscription_plans"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    stripe_product_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stripe_price_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    amount_cents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="usd", nullable=False)
    interval: Mapped[str] = mapped_column(String(16), default="month", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    business: Mapped["Business"] = relationship(back_populates="plans")
    memberships: Mapped[list["BusinessMembership"]] = relationship(back_populates="plan")


class BusinessMembership(Base):
    __tablename__ = "business_memberships"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    plan_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("business_subscription_plans.id", ondelete="SET NULL"),
        nullable=True,
    )
    member_user_id: Mapped[str | None] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    external_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[MembershipStatus] = mapped_column(
        Enum(
            MembershipStatus,
            name="membership_status",
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
        ),
        default=MembershipStatus.pending,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    business: Mapped["Business"] = relationship(back_populates="memberships")
    plan: Mapped["BusinessSubscriptionPlan | None"] = relationship(back_populates="memberships")
    member_user: Mapped["User | None"] = relationship(
        back_populates="memberships",
        foreign_keys=[member_user_id],
    )


class BusinessJoinRequest(Base):
    __tablename__ = "business_join_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[JoinRequestStatus] = mapped_column(
        Enum(
            JoinRequestStatus,
            name="join_request_status",
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
        ),
        default=JoinRequestStatus.pending,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    business: Mapped["Business"] = relationship(back_populates="join_requests")
    user: Mapped["User"] = relationship(back_populates="join_requests")


class Order(Base):
    """One ticket for one person and one event. pending holds a seat for 30 minutes."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "amount_cents > 0 AND commission_cents BETWEEN 0 AND amount_cents",
            name="ck_orders_amounts",
        ),
        CheckConstraint(
            "status <> 'paid' OR (paid_at IS NOT NULL AND stripe_payment_intent_id IS NOT NULL"
            " AND stripe_invoice_id IS NOT NULL)",
            name="ck_orders_paid",
        ),
        Index(
            "uq_orders_active",
            "event_id",
            "buyer_id",
            unique=True,
            postgresql_where=text("status IN ('pending','paid')"),
            sqlite_where=text("status IN ('pending','paid')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="RESTRICT"), nullable=False
    )
    buyer_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("connect_sellers.business_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    commission_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    vat_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locale: Mapped[str] = mapped_column(String(8), nullable=False, default="en")
    seller_name: Mapped[str] = mapped_column(String(255), nullable=False)
    seller_legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    seller_street: Mapped[str | None] = mapped_column(String(255), nullable=True)
    seller_postal_code: Mapped[str | None] = mapped_column(String(4), nullable=True)
    seller_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    seller_uid: Mapped[str | None] = mapped_column(String(15), nullable=True)
    seller_vat_rate_bps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stripe_invoice_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )
    invoice_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # When the event was to end at the time of the sale. Moving it earlier brings no money earlier.
    event_ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # The payout that brings the seller's share to the bank. Null: still held.
    payout_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ticket_payouts.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmation_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class TicketPayout(Base):
    """The seller's share of the tickets of one event, sent to the seller's bank after the event.

    The row and its orders are saved before Stripe is called, so a crash cannot pay twice.
    """

    __tablename__ = "ticket_payouts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("connect_sellers.business_id", ondelete="RESTRICT"),
        nullable=False,
    )
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    stripe_payout_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    # waiting, until the money is available at Stripe. Then what Stripe says about the payout.
    status: Mapped[str] = mapped_column(String(16), default="waiting", nullable=False)
    # Stripe answers a repeated key with the first answer, so a refused try needs a new key.
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class Reservation(Base):
    """A place that fbx takes no money for: paid to the organizer by TWINT or at the door."""

    __tablename__ = "reservations"
    __table_args__ = (
        Index(
            "uq_reservations_active",
            "event_id",
            "user_id",
            unique=True,
            postgresql_where=text("status IN ('reserved','paid')"),
            sqlite_where=text("status IN ('reserved','paid')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mode: Mapped[TicketMode] = mapped_column(_string_enum(TicketMode, "ticket_mode"), nullable=False)
    # reserved, paid (the organizer says so, fbx cannot see it) or canceled.
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    # Null: the organizer gave no price.
    amount_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    locale: Mapped[str] = mapped_column(String(8), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    @property
    def code(self) -> str:
        """What the visitor and the organizer both see, also on the TWINT payment."""
        return f"FBX-{self.id.hex[:8].upper()}"


class EventPayment(Base):
    """Old ticket sales. Nothing writes here any more, but the rows are payment records."""

    __tablename__ = "event_payments"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    event_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    buyer_id: Mapped[str] = mapped_column(String(128), nullable=False)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False)
    list_price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    fee_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    customer_total_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    stripe_session_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), default=EventPaymentStatus.paid.value, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    business: Mapped["Business"] = relationship()
