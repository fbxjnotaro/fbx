import uuid
from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform import connect_sellers, plus_billing, ticket_orders
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.models import (
    Business,
    BusinessMembership,
    BusinessSubscription,
    MembershipStatus,
    PlatformSubscription,
    StripeEvent,
    SubscriptionStatus,
    User,
    UserRole,
)
from fbx_platform.checkout_sync import apply_checkout_session_completed
from fbx_platform.stripe_service import (
    map_stripe_subscription_status,
    parse_connect_merchant_status,
    parse_period_end,
    verify_webhook_event,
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


def _handle_platform_event(db: Session, event: dict[str, Any]) -> None:
    event_type = event["type"]
    data_obj = event["data"]["object"]
    if plus_billing.handle_webhook(db, event_type, data_obj):
        return
    if event_type == "invoice.paid":
        ticket_orders.handle_invoice_paid(db, data_obj)
        return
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


def _process_once(
    db: Session, event: dict[str, Any], handle: Callable[[Session, dict[str, Any]], None]
) -> None:
    """Marked only after the handler returns, so Stripe's retry runs a failed one again."""
    if db.get(StripeEvent, event["id"]) is not None:
        return
    handle(db, event)
    db.add(StripeEvent(id=event["id"]))
    db.commit()


async def _receive(
    request: Request,
    db: Session,
    secret: str | None,
    handle: Callable[[Session, dict[str, Any]], None],
) -> dict[str, str]:
    event = verify_webhook_event(
        await request.body(), request.headers.get("stripe-signature"), secret
    )
    if event is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature")
    await run_in_threadpool(_process_once, db, event, handle)
    return {"status": "ok"}


@router.post("/stripe")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    return await _receive(
        request, db, get_settings().stripe_webhook_secret, _handle_platform_event
    )


@router.post("/stripe/connect")
async def stripe_connect_webhook(
    request: Request, db: Session = Depends(get_db)
) -> dict[str, str]:
    return await _receive(
        request, db, get_settings().stripe_connect_webhook_secret, connect_sellers.handle_webhook
    )
