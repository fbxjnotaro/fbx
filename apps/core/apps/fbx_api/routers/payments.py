import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user, get_owned_business
from apps.fbx_api.schemas import (
    CheckoutResponse,
    EventCheckoutConfirmRequest,
    EventCheckoutConfirmResponse,
    EventCheckoutRequest,
    EventTicketQuoteResponse,
    FeeSummaryResponse,
)
from fbx_platform.checkout_sync import checkout_session_is_paid
from fbx_platform.database import get_db
from fbx_platform.event_payment_service import (
    EventPaymentError,
    apply_event_ticket_payment,
    build_event_quote,
    create_event_checkout_session,
    quote_sample_ticket,
)
from fbx_platform.models import Business, User
from fbx_platform.stripe_service import create_payment_intent, retrieve_checkout_session

router = APIRouter(prefix="/payments", tags=["payments"])


class PaymentIntentCreate(BaseModel):
    amount: float = Field(gt=0, description="Amount in major currency units (e.g. dollars)")
    currency: str = Field(default="usd", min_length=3, max_length=3)


class PaymentIntentResponse(BaseModel):
    id: str
    client_secret: str


def _quote_to_response(
    quote,
    *,
    event_id: str | None = None,
    business_id: uuid.UUID | None = None,
) -> EventTicketQuoteResponse:
    return EventTicketQuoteResponse(
        event_id=event_id,
        business_id=business_id,
        list_price_cents=quote.list_price_cents,
        fee_cents=quote.fee_cents,
        customer_total_cents=quote.customer_total_cents,
        partner_net_cents=quote.partner_net_cents,
        fee_percent=quote.fee_percent,
        display_mode=quote.display_mode,
    )


@router.post("/intent", response_model=PaymentIntentResponse, status_code=status.HTTP_201_CREATED)
def create_intent(
    body: PaymentIntentCreate,
    user: User = Depends(get_current_user),
) -> PaymentIntentResponse:
    """Legacy PaymentIntent — prefer event-checkout for paid events."""
    result = create_payment_intent(
        amount_cents=int(round(body.amount * 100)),
        currency=body.currency.lower(),
        metadata={"fbx_user_id": user.id, "legacy": "true"},
    )
    return PaymentIntentResponse(id=result["id"], client_secret=result["client_secret"])


@router.get("/event-quote", response_model=EventTicketQuoteResponse)
def event_quote(
    event_id: str = Query(min_length=1),
    business_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventTicketQuoteResponse:
    try:
        quote, business, _event = build_event_quote(
            db, event_id=event_id, buyer=user, business_id=business_id
        )
        return _quote_to_response(quote, event_id=event_id, business_id=business.id)
    except EventPaymentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/fee-summary/{business_id}", response_model=FeeSummaryResponse)
def fee_summary(
    business_id: uuid.UUID,
    sample_list_price_cents: int = Query(default=5000, ge=100),
    business: Business = Depends(get_owned_business),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeeSummaryResponse:
    quote, _ = quote_sample_ticket(
        db,
        owner=user,
        business_id=business.id,
        sample_list_price_cents=sample_list_price_cents,
    )
    return FeeSummaryResponse(
        business_id=business.id,
        platform_fee_percent=quote.fee_percent,
        display_mode=quote.display_mode,
        sample_list_price_cents=sample_list_price_cents,
        sample_customer_total_cents=quote.customer_total_cents,
        sample_partner_net_cents=quote.partner_net_cents,
        sample_fee_cents=quote.fee_cents,
    )


@router.post("/event-checkout", response_model=CheckoutResponse, status_code=status.HTTP_201_CREATED)
def event_checkout(
    body: EventCheckoutRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckoutResponse:
    try:
        result = create_event_checkout_session(
            db,
            event_id=body.event_id,
            buyer=user,
            business_id=body.business_id,
        )
        return CheckoutResponse(
            session_id=result["session_id"],
            client_secret=result["client_secret"],
            checkout_url=result.get("checkout_url"),
        )
    except EventPaymentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.post("/event-checkout/confirm", response_model=EventCheckoutConfirmResponse)
def confirm_event_checkout(
    body: EventCheckoutConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventCheckoutConfirmResponse:
    session = retrieve_checkout_session(body.session_id)
    if not checkout_session_is_paid(session):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Checkout session is not paid",
        )
    metadata = session.get("metadata") or {}
    if metadata.get("fbx_checkout_kind") != "event_ticket":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Not an event ticket checkout session",
        )
    if metadata.get("fbx_event_id") != body.event_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Event id mismatch",
        )
    if metadata.get("fbx_user_id") and metadata.get("fbx_user_id") != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Checkout session belongs to another user",
        )

    payment = apply_event_ticket_payment(db, session=session, expected_buyer_id=user.id)
    return EventCheckoutConfirmResponse(
        joined=True,
        payment_id=payment.id if payment else None,
    )
