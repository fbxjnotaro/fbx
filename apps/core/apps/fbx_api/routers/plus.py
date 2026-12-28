from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user, get_optional_user
from apps.fbx_api.schemas import (
    PlusCardFormResponse,
    PlusCardResponse,
    PlusCardUpdate,
    PlusCheckoutRequest,
    PlusCheckoutResponse,
    PlusMeResponse,
    PlusOffersResponse,
    PlusPrice,
    PlusTotals,
    PlusZone,
)
from fbx_platform import plus_billing
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.event_expiry import as_utc
from fbx_platform.models import PlusSubscription, User, UserRole
from fbx_platform.plus import (
    CURRENCY,
    MINIMUM_EVENTS,
    PRICE_CENTS,
    count_offers,
    count_soon,
    count_totals,
    current_subscription,
    is_active,
    is_payment_failed,
)

router = APIRouter(prefix="/plus", tags=["plus"])


def _me(user: User, subscription: PlusSubscription | None) -> PlusMeResponse:
    active = subscription is not None and is_active(subscription)
    sees_offers = active or user.role == UserRole.admin or not get_settings().plus_enabled
    if subscription is None:
        return PlusMeResponse(active=False, sees_offers=sees_offers)
    period_end = subscription.current_period_end
    return PlusMeResponse(
        active=active,
        sees_offers=sees_offers,
        interval=subscription.interval,
        current_period_end=as_utc(period_end) if period_end else None,
        cancel_at_period_end=subscription.cancel_at_period_end,
        payment_failed=is_payment_failed(subscription),
    )


@router.get("/offers", response_model=PlusOffersResponse)
def get_offers(
    lat: float | None = Query(None, ge=-90, le=90),
    lng: float | None = Query(None, ge=-180, le=180),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> PlusOffersResponse:
    """Public prices and totals. A signed-in account also gets the count for its zone, never which events."""
    zone = None
    soon = count_soon(db)
    if user is not None and lat is not None and lng is not None:
        zone = PlusZone(count=count_offers(db, lat, lng))
    return PlusOffersResponse(
        enabled=get_settings().plus_enabled,
        currency=CURRENCY,
        prices=[PlusPrice(interval=key, amount_cents=cents) for key, cents in PRICE_CENTS.items()],
        publishable_key=(
            get_settings().stripe_publishable_key if plus_billing.checkout_available() else None
        ),
        minimum_events=MINIMUM_EVENTS,
        sale_count=soon,
        sale_open=soon >= MINIMUM_EVENTS,
        totals=PlusTotals(**count_totals(db)._asdict()),
        zone=zone,
    )


@router.get("/me", response_model=PlusMeResponse)
def get_my_plus(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> PlusMeResponse:
    return _me(user, current_subscription(db, user.id))


@router.post("/checkout", response_model=PlusCheckoutResponse)
def start_checkout(
    body: PlusCheckoutRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlusCheckoutResponse:
    return PlusCheckoutResponse(
        client_secret=plus_billing.start_checkout(db, user, body.interval)
    )


@router.post("/cancel", response_model=PlusMeResponse)
def cancel(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PlusMeResponse:
    return _me(user, plus_billing.set_cancel_at_period_end(db, user, cancel=True))


@router.post("/resume", response_model=PlusMeResponse)
def resume(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PlusMeResponse:
    return _me(user, plus_billing.set_cancel_at_period_end(db, user, cancel=False))


@router.get("/payment-method", response_model=PlusCardResponse)
def get_payment_method(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> PlusCardResponse:
    card = plus_billing.get_card(db, user) or {}
    return PlusCardResponse(**{field: card.get(field) for field in PlusCardResponse.model_fields})


@router.post("/payment-method", response_model=PlusCardFormResponse)
def start_payment_method_change(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> PlusCardFormResponse:
    form = plus_billing.start_card_change(db, user)
    return PlusCardFormResponse(client_secret=form.client_secret, intent=form.intent)


@router.put("/payment-method", status_code=status.HTTP_204_NO_CONTENT)
def finish_payment_method_change(
    body: PlusCardUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    plus_billing.finish_card_change(db, user, body.setup_intent_id)
