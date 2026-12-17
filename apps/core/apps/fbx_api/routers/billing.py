from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user
from apps.fbx_api.schemas import (
    BillingCancelRequest,
    BillingInvoiceItem,
    BillingInvoicesResponse,
    BillingPaymentMethodResponse,
    BillingSetupResponse,
    BillingSubscriptionItem,
    BillingSummaryResponse,
)
from fbx_platform.database import get_db
from fbx_platform.models import (
    Business,
    BusinessMembership,
    BusinessSubscription,
    MembershipStatus,
    PlatformSubscription,
    PlatformSubscriptionKind,
    SubscriptionStatus,
    User,
)
from fbx_platform.stripe_service import (
    cancel_stripe_subscription,
    create_setup_intent,
    ensure_customer,
    get_default_payment_method,
    list_customer_invoices,
    parse_period_end,
)
from fbx_platform.subscription_service import get_active_platform_subscription

router = APIRouter(prefix="/billing", tags=["billing"])

PARTNER_PRICE_CENTS = 3900
BUSINESS_ENTITY_CENTS = 4900


@router.get("/summary", response_model=BillingSummaryResponse)
def billing_summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingSummaryResponse:
    platform_item: BillingSubscriptionItem | None = None
    platform_sub = get_active_platform_subscription(db, user.id)
    if platform_sub:
        platform_item = BillingSubscriptionItem(
            id=platform_sub.stripe_subscription_id or str(platform_sub.id),
            kind="platform_partner",
            label="FBX Partner",
            status=platform_sub.status,
            current_period_end=platform_sub.current_period_end,
            amount_cents=PARTNER_PRICE_CENTS,
        )

    business_items: list[BillingSubscriptionItem] = []
    businesses = db.scalars(select(Business).where(Business.owner_id == user.id)).all()
    for business in businesses:
        sub = db.scalar(
            select(BusinessSubscription).where(BusinessSubscription.business_id == business.id)
        )
        if sub is None:
            continue
        business_items.append(
            BillingSubscriptionItem(
                id=sub.stripe_subscription_id or str(sub.id),
                kind="business_entity",
                label=business.title,
                status=sub.status,
                current_period_end=sub.current_period_end,
                amount_cents=BUSINESS_ENTITY_CENTS,
                business_id=business.id,
            )
        )

    return BillingSummaryResponse(
        platform_subscription=platform_item,
        business_subscriptions=business_items,
    )


@router.get("/invoices", response_model=BillingInvoicesResponse)
def billing_invoices(
    limit: int = Query(20, ge=1, le=100),
    starting_after: str | None = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingInvoicesResponse:
    if not user.stripe_customer_id:
        return BillingInvoicesResponse(items=[], has_more=False)

    raw_items, has_more = list_customer_invoices(
        user.stripe_customer_id,
        limit=limit,
        starting_after=starting_after,
    )
    items = [
        BillingInvoiceItem(
            id=inv["id"],
            number=inv.get("number"),
            status=inv.get("status"),
            amount_due=inv.get("amount_due") or 0,
            currency=inv.get("currency") or "usd",
            created=parse_period_end(inv.get("created")),
            hosted_invoice_url=inv.get("hosted_invoice_url"),
            pdf_url=inv.get("invoice_pdf"),
        )
        for inv in raw_items
    ]
    return BillingInvoicesResponse(items=items, has_more=has_more)


@router.get("/payment-method", response_model=BillingPaymentMethodResponse)
def billing_payment_method(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingPaymentMethodResponse:
    if not user.stripe_customer_id:
        return BillingPaymentMethodResponse()
    pm = get_default_payment_method(user.stripe_customer_id)
    if pm is None:
        return BillingPaymentMethodResponse()
    return BillingPaymentMethodResponse(
        brand=pm.get("brand"),
        last4=pm.get("last4"),
        exp_month=pm.get("exp_month"),
        exp_year=pm.get("exp_year"),
    )


@router.post("/payment-method/setup", response_model=BillingSetupResponse)
def billing_payment_method_setup(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BillingSetupResponse:
    customer_id = ensure_customer(user.stripe_customer_id, user.email, user.id)
    if user.stripe_customer_id != customer_id:
        user.stripe_customer_id = customer_id
        db.commit()
    setup = create_setup_intent(customer_id)
    return BillingSetupResponse(client_secret=setup["client_secret"])


@router.post("/subscription/cancel", status_code=status.HTTP_204_NO_CONTENT)
def billing_cancel_subscription(
    body: BillingCancelRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    if body.kind == "platform_partner":
        sub = db.scalar(
            select(PlatformSubscription).where(
                PlatformSubscription.user_id == user.id,
                PlatformSubscription.kind == PlatformSubscriptionKind.partner,
            )
        )
        if sub is None or not sub.stripe_subscription_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found")
        if sub.stripe_subscription_id != body.subscription_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Subscription mismatch")
        cancel_stripe_subscription(sub.stripe_subscription_id, at_period_end=body.at_period_end)
        if body.at_period_end:
            sub.status = SubscriptionStatus.active
        else:
            sub.status = SubscriptionStatus.canceled
        db.commit()
        return

    if body.kind == "business_entity":
        business_sub = db.scalar(
            select(BusinessSubscription).where(
                BusinessSubscription.stripe_subscription_id == body.subscription_id
            )
        )
        if business_sub is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found")
        business = db.get(Business, business_sub.business_id)
        if business is None or business.owner_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not business owner")
        cancel_stripe_subscription(body.subscription_id, at_period_end=body.at_period_end)
        if body.at_period_end:
            business_sub.status = SubscriptionStatus.active
        else:
            business_sub.status = SubscriptionStatus.canceled
            business.is_verified = False
        db.commit()
        return

    if body.kind == "business_plan":
        membership = db.scalar(
            select(BusinessMembership).where(
                BusinessMembership.stripe_subscription_id == body.subscription_id,
                BusinessMembership.member_user_id == user.id,
            )
        )
        if membership is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found")
        business = db.get(Business, membership.business_id)
        connect_account = business.stripe_connect_account_id if business else None
        cancel_stripe_subscription(
            body.subscription_id,
            at_period_end=body.at_period_end,
            stripe_account=connect_account,
        )
        if not body.at_period_end:
            membership.status = MembershipStatus.canceled
        db.commit()
        return

    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unsupported kind")
