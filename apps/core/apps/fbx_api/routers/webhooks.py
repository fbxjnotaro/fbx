import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform import plus_billing
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.models import (
    Business,
    BusinessMembership,
    BusinessSubscription,
    MembershipStatus,
    PlatformSubscription,
    SubscriptionStatus,
    User,
    UserRole,
)
from fbx_platform.checkout_sync import apply_checkout_session_completed
from fbx_platform.stripe_service import (
    construct_webhook_event,
    map_stripe_subscription_status,
    parse_connect_merchant_status,
    parse_period_end,
)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def _apply_subscription_update(
    db: Session,
    stripe_sub_id: str,
    stripe_status: str,
    period_end: int | None,
) -> None:
    status_value = SubscriptionStatus(map_stripe_subscription_status(stripe_status))
    period = parse_period_end(period_end)

    platform = db.scalar(
        select(PlatformSubscription).where(PlatformSubscription.stripe_subscription_id == stripe_sub_id)
    )
    if platform:
        platform.status = status_value
        platform.current_period_end = period
        if status_value == SubscriptionStatus.active:
            user = db.get(User, platform.user_id)
            if user and user.role != UserRole.admin:
                user.role = UserRole.partner
        db.commit()
        return

    biz_sub = db.scalar(
        select(BusinessSubscription).where(BusinessSubscription.stripe_subscription_id == stripe_sub_id)
    )
    if biz_sub:
        biz_sub.status = status_value
        biz_sub.current_period_end = period
        business = db.get(Business, biz_sub.business_id)
        if business and status_value == SubscriptionStatus.active:
            business.is_verified = True
        db.commit()
        return

    membership = db.scalar(
        select(BusinessMembership).where(BusinessMembership.stripe_subscription_id == stripe_sub_id)
    )
    if membership:
        membership.status = (
            MembershipStatus.active
            if status_value == SubscriptionStatus.active
            else MembershipStatus.canceled
        )
        db.commit()


def _find_business_for_connect_account(db: Session, account: dict) -> Business | None:
    account_id = account.get("id")
    if account_id:
        business = db.scalar(
            select(Business).where(Business.stripe_connect_account_id == str(account_id))
        )
        if business:
            return business

    metadata = account.get("metadata") or {}
    business_id = metadata.get("fbx_business_id")
    if business_id:
        try:
            return db.get(Business, uuid.UUID(str(business_id)))
        except ValueError:
            return None
    return None


def _handle_connect_account_updated(db: Session, account: dict) -> None:
    business = _find_business_for_connect_account(db, account)
    if business is None:
        return

    status = parse_connect_merchant_status(account)
    if account.get("id") and not business.stripe_connect_account_id:
        business.stripe_connect_account_id = str(account["id"])

    business.connect_onboarding_complete = status.onboarding_complete
    db.commit()


@router.post("/stripe")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    payload = await request.body()
    sig = request.headers.get("stripe-signature")
    settings_event = construct_webhook_event(payload, sig)

    settings = get_settings()
    if settings_event is None and settings.stripe_enabled and settings.stripe_webhook_secret:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature")

    if settings_event is None:
        # Stub mode for local dev: accept JSON body directly
        if not payload:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty payload")
        import json

        try:
            event = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON") from exc
    else:
        event = settings_event if isinstance(settings_event, dict) else settings_event.to_dict()

    event_type = event.get("type")
    data_obj = (event.get("data") or {}).get("object") or {}

    if settings_event is not None and await run_in_threadpool(
        plus_billing.handle_webhook, db, event_type, data_obj
    ):
        return {"status": "ok"}

    if event_type == "checkout.session.completed":
        apply_checkout_session_completed(db, data_obj)
    elif event_type in ("customer.subscription.updated", "customer.subscription.deleted"):
        _apply_subscription_update(
            db,
            data_obj.get("id"),
            data_obj.get("status", "canceled"),
            data_obj.get("current_period_end"),
        )
    elif event_type in ("v2.core.account.updated", "v2.core.account.created", "account.updated"):
        _handle_connect_account_updated(db, data_obj)

    return {"status": "ok"}
