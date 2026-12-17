from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user
from apps.fbx_api.schemas import (
    CheckoutConfirmRequest,
    CheckoutConfirmResponse,
    CheckoutResponse,
    PlatformCheckoutRequest,
    PlatformSubscriptionSummary,
    PortalResponse,
)
from fbx_platform.checkout_sync import apply_checkout_session_completed, checkout_session_is_paid
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.models import (
    PlatformSubscriptionKind,
    User,
)
from fbx_platform.stripe_service import (
    create_checkout_session,
    ensure_customer,
    list_checkout_sessions,
    retrieve_checkout_session,
)
from fbx_platform.subscription_service import get_active_platform_subscription

router = APIRouter(prefix="/platform", tags=["platform"])

PARTNER_PRICE_CENTS = 3900


@router.get("/subscription", response_model=PlatformSubscriptionSummary)
def get_platform_subscription(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlatformSubscriptionSummary:
    sub = get_active_platform_subscription(db, user.id)
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No platform subscription")
    return PlatformSubscriptionSummary(
        kind=sub.kind,
        status=sub.status,
        current_period_end=sub.current_period_end,
    )


@router.post("/checkout", response_model=CheckoutResponse)
def platform_checkout(
    body: PlatformCheckoutRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutResponse:
    if body.kind != PlatformSubscriptionKind.partner:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unsupported kind")

    existing = get_active_platform_subscription(db, user.id)
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already subscribed")

    settings = get_settings()
    customer_id = ensure_customer(user.stripe_customer_id, user.email, user.id)
    if user.stripe_customer_id != customer_id:
        user.stripe_customer_id = customer_id
        db.commit()

    session = create_checkout_session(
        customer_id=customer_id,
        price_id=settings.stripe_partner_price_id,
        amount_cents=PARTNER_PRICE_CENTS,
        mode="subscription",
        return_url=settings.stripe_checkout_return_url,
        metadata={
            "fbx_checkout_kind": "platform_partner",
            "fbx_user_id": user.id,
            "product_name": "FBX Partner",
        },
    )
    return CheckoutResponse(
        session_id=session["id"],
        client_secret=session["client_secret"],
        checkout_url=session.get("url"),
    )


@router.post("/checkout/confirm", response_model=CheckoutConfirmResponse)
def confirm_platform_checkout(
    body: CheckoutConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutConfirmResponse:
    """Sync Partner subscription after Stripe redirect (webhook fallback)."""
    session = retrieve_checkout_session(body.session_id)
    if not checkout_session_is_paid(session):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Checkout session is not paid",
        )

    metadata = session.get("metadata") or {}
    owner_id = metadata.get("fbx_user_id")
    if owner_id and owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Checkout session does not belong to current user",
        )
    if not owner_id:
        metadata = {**metadata, "fbx_user_id": user.id}
        session = {**session, "metadata": metadata}

    apply_checkout_session_completed(db, session)
    db.refresh(user)
    return _confirm_response(user, db)


def _confirm_response(user: User, db: Session) -> CheckoutConfirmResponse:
    platform_sub = get_active_platform_subscription(db, user.id)
    platform_summary = None
    if platform_sub:
        platform_summary = PlatformSubscriptionSummary(
            kind=platform_sub.kind,
            status=platform_sub.status,
            current_period_end=platform_sub.current_period_end,
        )
    return CheckoutConfirmResponse(role=user.role, platform_subscription=platform_summary)


@router.post("/checkout/sync", response_model=CheckoutConfirmResponse)
def sync_platform_checkout_from_stripe(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutConfirmResponse:
    """Apply the latest paid Partner Checkout for this user (webhook recovery)."""
    existing = get_active_platform_subscription(db, user.id)
    if existing is not None:
        db.refresh(user)
        return _confirm_response(user, db)

    if not user.stripe_customer_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No Stripe customer — complete Partner checkout first",
        )

    for session in list_checkout_sessions(customer_id=user.stripe_customer_id):
        metadata = session.get("metadata") or {}
        if metadata.get("fbx_checkout_kind") != "platform_partner":
            continue
        if not checkout_session_is_paid(session):
            continue
        owner_id = metadata.get("fbx_user_id")
        if owner_id and owner_id != user.id:
            continue
        if not owner_id:
            session = {**session, "metadata": {**metadata, "fbx_user_id": user.id}}
        apply_checkout_session_completed(db, session)
        db.refresh(user)
        return _confirm_response(user, db)

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No completed Partner checkout found in Stripe",
    )


@router.post("/portal", response_model=PortalResponse)
def platform_portal(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PortalResponse:
    """Deprecated — use in-app billing hub at GET /v1/billing/summary."""
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Billing Portal is disabled. Use the in-app billing hub.",
    )
