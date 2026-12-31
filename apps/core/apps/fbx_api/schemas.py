from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from fbx_platform.event_input import RowError
from fbx_platform.models import (
    EventKind,
    EventSource,
    EventStatus,
    JoinRequestStatus,
    MediaPlatform,
    MediaStatus,
    MembershipStatus,
    PlatformSubscriptionKind,
    ReportReason,
    SubscriptionStatus,
    TicketMode,
    TranslationStatus,
    UserRole,
)


class HealthResponse(BaseModel):
    status: str
    database: str


class CredentialsRequest(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=256)


class EmailRequest(BaseModel):
    email: str = Field(max_length=320)


class TokenRequest(BaseModel):
    token: str = Field(max_length=200)


class PasswordResetConfirm(BaseModel):
    token: str = Field(max_length=200)
    password: str = Field(max_length=256)


class AcceptedResponse(BaseModel):
    """Same answer whether or not the address has an account."""

    status: Literal["accepted"] = "accepted"


class SessionUserResponse(BaseModel):
    id: str
    email: str | None
    display_name: str | None
    email_verified: bool
    role: UserRole


class SecondFactorStatus(BaseModel):
    enabled: bool
    # Whether this session gave a code recently enough for the seller area.
    verified: bool
    recovery_codes_left: int


class SecondFactorCode(BaseModel):
    code: str = Field(min_length=1, max_length=40)


class SecondFactorSecret(BaseModel):
    secret: str
    qr_image: str


class RecoveryCodesResponse(BaseModel):
    recovery_codes: list[str]


class AccountClosureStatus(BaseModel):
    # Why the account cannot be closed here. None: it can.
    blocked_by: Literal["admin", "business", "membership", "no_email"] | None
    events: int
    plus: bool
    # Until when fbx Plus is paid. None without a running plan.
    plus_paid_until: datetime | None
    # Paid tickets for events that have not ended.
    tickets: int
    # True when payment records stay after the closure.
    payments: bool


class AccountClosureStart(BaseModel):
    locale: str = Field(default="en", max_length=16)


class AccountClosureConfirm(AccountClosureStart):
    code: str = Field(min_length=1, max_length=40)


class GoogleStartRequest(BaseModel):
    locale: str = Field(default="en", max_length=16)


class GoogleStartResponse(BaseModel):
    authorize_url: str


class GoogleTicketRequest(BaseModel):
    ticket: str = Field(max_length=200)


class GooglePendingResponse(BaseModel):
    outcome: Literal["signup", "link_required"]
    email: str | None
    name: str | None
    email_trusted: bool


class GoogleSignupRequest(BaseModel):
    ticket: str = Field(max_length=200)
    name: str = Field(max_length=120)
    email: str = Field(max_length=320)
    accept_terms: bool


class GoogleLinkRequest(BaseModel):
    ticket: str = Field(max_length=200)
    email: str = Field(max_length=320)
    password: str = Field(max_length=256)


class UserProfileResponse(BaseModel):
    interests: list[str] = Field(default_factory=list)
    location: str | None = None
    location_latitude: float | None = None
    location_longitude: float | None = None
    capabilities: dict | None = None


class PlatformSubscriptionSummary(BaseModel):
    kind: PlatformSubscriptionKind
    status: SubscriptionStatus
    current_period_end: datetime | None = None


class UserMeResponse(BaseModel):
    id: str
    email: str | None
    display_name: str | None
    photo_url: str | None
    role: UserRole
    preferred_locale: str | None = None
    profile: UserProfileResponse | None = None
    platform_subscription: PlatformSubscriptionSummary | None = None
    owned_businesses_count: int = 0

    model_config = {"from_attributes": True}


ProfileInterest = Literal["sport", "fitness", "wellness", "free_food", "free_drink"]


class UserMeUpdate(BaseModel):
    display_name: str | None = None
    preferred_locale: str | None = None
    interests: list[ProfileInterest] | None = None
    location: str | None = Field(default=None, max_length=200)
    capabilities: dict | None = None


class LanguageResponse(BaseModel):
    code: str
    name: str
    native_name: str
    flag_emoji: str


class EventTranslationResponse(BaseModel):
    title: str
    description: str
    translation_status: TranslationStatus


class OwnMediaResponse(BaseModel):
    model_config = {"from_attributes": True}

    url: str
    platform: MediaPlatform
    status: MediaStatus


class EventTickets(BaseModel):
    mode: TicketMode
    url: str | None
    commission_bps: int | None
    fee_on_top: bool


class EventResponse(BaseModel):
    id: UUID
    owner_id: str
    name: str
    description: str
    location: str
    latitude: float | None
    longitude: float | None
    starts_at: datetime
    ends_at: datetime
    is_all_day: bool
    is_public: bool
    # Null when the price is unknown.
    price: float | None
    member_limit: int
    color: int | None
    recurrence_rule: str
    external_id: str | None
    business_id: UUID | None
    timezone: str
    price_cents: int | None
    currency: str
    tags: list[str]
    free_entry: bool
    # Null when the viewer may not know whether the event has free food or drink.
    free_food: bool | None
    free_drink: bool | None
    free_offer: str | None
    kind: EventKind | None
    source: EventSource
    source_name: str | None
    source_url: str | None
    organizer_email: str | None
    status: EventStatus
    active: bool
    on_map: bool
    # Whether the public link opens. Stays true after the event has ended.
    has_page: bool
    source_locale: str
    listing_credits_spent: int
    commission_bps: int
    ticket_mode: TicketMode | None
    # Only in the list of one's own events: it sells on fbx, or somebody has a place.
    has_sales: bool = False
    translations: dict[str, EventTranslationResponse]
    # Only for who can edit the event, and only when one event is asked for.
    media: list[OwnMediaResponse] | None = None
    tickets: EventTickets | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EventErrorsResponse(BaseModel):
    errors: list[RowError]


class EventBulkRow(BaseModel):
    row: int
    external_id: str | None
    title: str
    starts_at: datetime
    status: EventStatus
    action: Literal["create", "update"]


class EventBulkResult(BaseModel):
    rows: list[EventBulkRow]
    errors: list[RowError]
    created: list[EventResponse] = Field(default_factory=list)
    updated: list[EventResponse] = Field(default_factory=list)


class EventBulkDelete(BaseModel):
    ids: list[UUID] = Field(min_length=1, max_length=500)


class EventBulkDeleteResult(BaseModel):
    deleted: int


class AdminEventResponse(EventResponse):
    owner_email: str | None = None


class AdminAccountResponse(BaseModel):
    id: str
    email: str | None
    display_name: str | None
    role: UserRole
    status: str
    email_verified: bool


class AdminBusinessResponse(BaseModel):
    id: UUID
    title: str
    email: str
    owner_id: str
    owner_email: str | None
    is_verified: bool


class EventGeoSearchResponse(BaseModel):
    id: str
    # Full id: opens the public page and its data.
    page_id: UUID
    timezone: str
    is_all_day: bool
    title: str
    description: str
    latitude: float
    longitude: float
    start_time: str
    end_time: str
    tags: list[str]
    venue: str
    # Null when the price is unknown. Free events carry the `free_entry` tag.
    price_cents: int | None
    currency: str
    source_name: str | None
    source_url: str | None
    host: dict
    # Null when the viewer may not know whether the event has free food or drink.
    free_offer: str | None
    attendees_count: int
    max_capacity: int
    added_by_admin: bool
    ticket: dict | None = None


class PublicMedia(BaseModel):
    model_config = {"from_attributes": True}

    platform: MediaPlatform
    url: str
    embed_url: str


class EventPageResponse(EventGeoSearchResponse):
    source_locale: str
    ended: bool
    media: list[PublicMedia]
    # Only for the owner: the links that visitors do not see.
    hidden_media: list[OwnMediaResponse] | None = None


class EventReportRequest(BaseModel):
    reason: ReportReason
    message: str = Field(default="", max_length=500)


class AdminMediaResponse(BaseModel):
    id: UUID
    event_id: UUID
    event_name: str
    owner_email: str | None
    platform: MediaPlatform
    url: str
    embed_url: str
    status: MediaStatus


class AdminMediaDecision(BaseModel):
    status: Literal[MediaStatus.approved, MediaStatus.rejected]


class AdminReportResponse(BaseModel):
    id: UUID
    event_id: UUID
    event_name: str
    reason: ReportReason
    message: str
    created_at: datetime


class AdminModerationResponse(BaseModel):
    media: list[AdminMediaResponse]
    reports: list[AdminReportResponse]


class EventGeoSearchResult(BaseModel):
    events: list[EventGeoSearchResponse]
    total: int
    has_more: bool


PlusInterval = Literal["month", "year"]


class PlusPrice(BaseModel):
    interval: PlusInterval
    amount_cents: int


class PlusZone(BaseModel):
    count: int


class PlusTotals(BaseModel):
    free_entry: int
    # With free food or drink.
    free_offer: int


class PlusOffersResponse(BaseModel):
    # False while fbx Plus is switched off, so the site does not link to it.
    enabled: bool
    currency: str
    prices: list[PlusPrice]
    # Null while payments are not configured.
    publishable_key: str | None
    minimum_events: int
    # Decided by all of fbx, never by the zone.
    sale_open: bool
    # What `minimum_events` is compared with: offers in the next 90 days.
    sale_count: int
    # Everything on the map, for everyone. It does not decide the sale.
    totals: PlusTotals
    # Only with a session and a point.
    zone: PlusZone | None


class PlusCheckoutRequest(BaseModel):
    interval: PlusInterval


class PlusCheckoutResponse(BaseModel):
    client_secret: str


class PlusMeResponse(BaseModel):
    active: bool
    sees_offers: bool
    interval: PlusInterval | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool = False
    payment_failed: bool = False


class PlusCardResponse(BaseModel):
    brand: str | None = None
    last4: str | None = None
    exp_month: int | None = None
    exp_year: int | None = None


class PlusCardFormResponse(BaseModel):
    client_secret: str
    intent: Literal["payment", "setup"]


class PlusCardUpdate(BaseModel):
    setup_intent_id: str = Field(pattern=r"^seti_\w+$", max_length=255)


class PaginatedResponse(BaseModel):
    items: list
    total: int
    limit: int
    offset: int


class PlatformCheckoutRequest(BaseModel):
    kind: PlatformSubscriptionKind = PlatformSubscriptionKind.partner


class SellerStartRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    entity_type: Literal["individual", "company"]


class SellerTax(BaseModel):
    legal_name: str | None = None
    street: str | None = None
    postal_code: str | None = None
    city: str | None = None
    uid: str | None = None
    vat_rate_bps: int | None = None


class SellerTaxRequest(BaseModel):
    legal_name: str | None = Field(default=None, max_length=255)
    street: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=4)
    city: str | None = Field(default=None, max_length=100)
    uid: str | None = Field(default=None, max_length=32)
    vat_rate_bps: int | None = None


class SellerBusiness(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    title: str
    entity_type: str | None
    tax: SellerTax


class SellerAccount(BaseModel):
    model_config = {"from_attributes": True}

    card_payments_status: str
    transfers_status: str
    requirements_status: str | None


class SellerMeResponse(BaseModel):
    publishable_key: str
    business: SellerBusiness | None
    account: SellerAccount | None


class SellerSessionResponse(BaseModel):
    client_secret: str


class BusinessSubscriptionSummary(BaseModel):
    status: SubscriptionStatus
    current_period_end: datetime | None = None


class CheckoutResponse(BaseModel):
    session_id: str
    client_secret: str
    checkout_url: str | None = None


class CheckoutConfirmRequest(BaseModel):
    session_id: str = Field(min_length=1)


class CheckoutConfirmResponse(BaseModel):
    role: UserRole
    platform_subscription: PlatformSubscriptionSummary | None = None


class BusinessCheckoutConfirmResponse(BaseModel):
    is_verified: bool
    subscription: BusinessSubscriptionSummary | None = None


class PlanCheckoutConfirmResponse(BaseModel):
    membership_id: UUID
    status: MembershipStatus


class PortalResponse(BaseModel):
    url: str


class BillingSubscriptionItem(BaseModel):
    id: str
    kind: str
    label: str
    status: SubscriptionStatus
    current_period_end: datetime | None = None
    amount_cents: int | None = None
    business_id: UUID | None = None


class BillingSummaryResponse(BaseModel):
    platform_subscription: BillingSubscriptionItem | None = None
    business_subscriptions: list[BillingSubscriptionItem] = Field(default_factory=list)


class BillingInvoiceItem(BaseModel):
    id: str
    number: str | None = None
    status: str | None = None
    amount_due: int = 0
    currency: str = "usd"
    created: datetime | None = None
    hosted_invoice_url: str | None = None
    pdf_url: str | None = None


class BillingInvoicesResponse(BaseModel):
    items: list[BillingInvoiceItem]
    has_more: bool = False


class BillingPaymentMethodResponse(BaseModel):
    brand: str | None = None
    last4: str | None = None
    exp_month: int | None = None
    exp_year: int | None = None


class BillingSetupResponse(BaseModel):
    client_secret: str


class BillingCancelRequest(BaseModel):
    subscription_id: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    at_period_end: bool = True


class BusinessCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = ""
    email: str = Field(min_length=3, max_length=320)


class BusinessUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    email: str | None = Field(default=None, min_length=3, max_length=320)
    bank_name: str | None = None
    swift_code: str | None = None
    iban: str | None = None
    event_fee_display_mode: Literal["included", "on_top"] | None = None


class BusinessResponse(BaseModel):
    id: UUID
    owner_id: str
    title: str
    description: str
    email: str
    bank_name: str | None
    swift_code: str | None
    iban: str | None
    is_verified: bool
    connect_onboarding_complete: bool
    country: str | None = None
    entity_type: str | None = None
    connect_onboarding_mode: str = "embedded"
    connect_wizard_step: int = 0
    event_fee_display_mode: str = "included"
    platform_fee_percent: float | None = None
    subscription: BusinessSubscriptionSummary | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FeeSummaryResponse(BaseModel):
    business_id: UUID
    platform_fee_percent: float
    display_mode: str
    sample_list_price_cents: int = 5000
    sample_customer_total_cents: int
    sample_partner_net_cents: int
    sample_fee_cents: int


class BusinessOverviewItem(BaseModel):
    id: UUID
    title: str
    email: str
    is_verified: bool
    connect_onboarding_complete: bool
    charges_enabled: bool = False
    payouts_enabled: bool = False
    member_count: int = 0
    active_members: int = 0
    pending_requests: int = 0
    mrr_cents: int = 0
    plan_count: int = 0
    stripe_available_cents: int | None = None
    stripe_pending_cents: int | None = None


class PartnerOverviewResponse(BaseModel):
    businesses: list[BusinessOverviewItem]
    total_mrr_cents: int = 0
    total_members: int = 0
    total_active_members: int = 0
    total_pending_requests: int = 0
    total_stripe_available_cents: int | None = None
    total_stripe_pending_cents: int | None = None


class BusinessPlanCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    amount_cents: int = Field(ge=100)
    currency: str = "usd"
    interval: str = "month"


class BusinessPlanUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    is_active: bool | None = None


class BusinessPlanResponse(BaseModel):
    id: UUID
    business_id: UUID
    name: str
    description: str
    amount_cents: int
    currency: str
    interval: str
    is_active: bool
    stripe_product_id: str | None
    stripe_price_id: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MembershipCreate(BaseModel):
    external_email: str | None = Field(default=None, max_length=320)
    plan_id: UUID | None = None


class MembershipResponse(BaseModel):
    id: UUID
    business_id: UUID
    plan_id: UUID | None
    member_user_id: str | None
    external_email: str | None
    status: MembershipStatus
    created_at: datetime
    updated_at: datetime
    plan_name: str | None = None
    plan_amount_cents: int | None = None
    business_title: str | None = None
    member_display_name: str | None = None
    member_email: str | None = None

    model_config = {"from_attributes": True}


class JoinRequestResponse(BaseModel):
    id: UUID
    business_id: UUID
    user_id: str
    status: JoinRequestStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class ConnectOnboardResponse(BaseModel):
    url: str


class ConnectFieldDescriptor(BaseModel):
    path: str
    label: str
    type: str = "text"
    required: bool = True


class ConnectStatusResponse(BaseModel):
    account_id: str | None
    onboarding_complete: bool
    charges_enabled: bool = False
    payouts_enabled: bool = False
    requirements_due: list[str] = []


class ConnectInitRequest(BaseModel):
    country: str = Field(min_length=2, max_length=2)
    entity_type: str = Field(pattern="^(individual|company)$")
    currency: str = "usd"


class ConnectInitResponse(BaseModel):
    account_id: str
    country: str
    entity_type: str
    wizard_step: int
    requirements_due: list[str] = []
    requirements_entries: list[dict] = []
    fields: list[ConnectFieldDescriptor] = []
    minimum_deadline_status: str | None = None
    onboarding_mode: str = "embedded"


class ConnectRequirementsResponse(BaseModel):
    account_id: str | None
    requirements_due: list[str] = []
    requirements_entries: list[dict] = []
    fields: list[ConnectFieldDescriptor] = []
    minimum_deadline_status: str | None = None
    wizard_step: int = 0
    charges_enabled: bool = False
    payouts_enabled: bool = False
    onboarding_complete: bool = False
    onboarding_mode: str = "embedded"


class ConnectUpdateIdentityRequest(BaseModel):
    identity: dict | None = None
    display_name: str | None = None
    contact_email: str | None = None


class ConnectPersonTokenRequest(BaseModel):
    person: dict


class ConnectPersonTokenResponse(BaseModel):
    person_token_id: str
    wizard_step: int


class ConnectPersonRequest(BaseModel):
    person_token_id: str
    relationship: dict | None = None


class ConnectDocumentsRequest(BaseModel):
    target: str = Field(pattern="^(individual|representative)$")
    front_file_id: str
    back_file_id: str | None = None


class ConnectBankCompleteRequest(BaseModel):
    financial_connections_account_id: str


class ConnectAcceptTosRequest(BaseModel):
    ip: str | None = None


class ConnectConfigResponse(BaseModel):
    publishable_key: str | None
    stripe_api_version: str
    token_mode: str = "secret"


class ConnectBankSessionResponse(BaseModel):
    client_secret: str
    session_id: str


class ConnectSubmitResponse(BaseModel):
    onboarding_complete: bool
    charges_enabled: bool
    requirements_due: list[str] = []


class ConnectHostedFallbackResponse(BaseModel):
    url: str
