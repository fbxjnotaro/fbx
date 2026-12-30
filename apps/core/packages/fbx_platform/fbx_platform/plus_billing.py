"""fbx Plus payments. Stripe is only the payment API: every screen is on the fbx site."""

from __future__ import annotations

from typing import Any, Literal, NamedTuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from fbx_platform.config import get_settings
from fbx_platform.models import PlusSubscription, User, UserStatus
from fbx_platform.plus import (
    CURRENCY,
    MINIMUM_EVENTS,
    PRICE_CENTS,
    count_soon,
    current_subscription,
    is_payment_failed,
)
from fbx_platform.plus_mail import send_cancelled, send_payment_failed, send_payment_received
from fbx_platform.stripe_service import _account_to_dict, parse_period_end, stripe_api

Interval = Literal["month", "year"]

CHECKOUT_KIND = "plus"
PRODUCT_ID = "fbx_plus"
LIVE_STATUSES = {"active", "trialing", "past_due", "unpaid", "paused"}
_INVOICE_WITH_SECRET = "latest_invoice.confirmation_secret"


class CardForm(NamedTuple):
    client_secret: str
    intent: Literal["payment", "setup"]


def price_id(interval: Interval) -> str | None:
    settings = get_settings()
    return settings.stripe_plus_year_price_id if interval == "year" else settings.stripe_plus_month_price_id


def checkout_available() -> bool:
    """Without the webhook secret a payment would never activate Plus, so it is not on sale."""
    settings = get_settings()
    return bool(
        settings.plus_enabled
        and settings.stripe_secret_key
        and settings.stripe_publishable_key
        and settings.stripe_webhook_secret
        and price_id("month")
        and price_id("year")
    )


def start_checkout(db: Session, user: User, interval: Interval) -> str:
    """Client secret of the first payment. Nothing is active until the webhook says it is paid."""
    if current_subscription(db, user.id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_plus")
    if count_soon(db) < MINIMUM_EVENTS:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="sale_closed")
    if not checkout_available():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="plus_unavailable")

    stripe = stripe_api()
    customer_id = _ensure_customer(db, stripe, user)
    # One checkout at a time per account, or two tabs could start two subscriptions.
    _lock_buyer(db, user.id)
    price = price_id(interval)
    unfinished = None
    for subscription in _customer_subscriptions(stripe, customer_id):
        if subscription["status"] in LIVE_STATUSES:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="already_plus")
        if subscription["status"] != "incomplete":
            continue
        if unfinished is None and _price(subscription)["id"] == price and _client_secret(subscription):
            unfinished = subscription
        else:
            stripe.Subscription.cancel(subscription["id"])
    if unfinished is None:
        _assert_price(stripe, price, interval)
        unfinished = _account_to_dict(
            stripe.Subscription.create(
                customer=customer_id,
                items=[{"price": price}],
                payment_behavior="default_incomplete",
                payment_settings={
                    "payment_method_types": ["card"],
                    "save_default_payment_method": "on_subscription",
                },
                metadata={"fbx_checkout_kind": CHECKOUT_KIND, "fbx_user_id": user.id},
                expand=[_INVOICE_WITH_SECRET],
            )
        )
    db.commit()
    return _client_secret(unfinished)


def set_cancel_at_period_end(db: Session, user: User, cancel: bool) -> PlusSubscription:
    """Stored at once, so the page is right before the webhook arrives. The webhook sends the e-mail."""
    # The webhook takes the same lock, so an older state cannot overwrite a newer one.
    _lock_user(db, user.id)
    stripe, subscription = _managed(db, user)
    stripe_id = subscription.stripe_subscription_id
    if cancel and is_payment_failed(subscription):
        answer = stripe.Subscription.cancel(stripe_id)
    else:
        answer = stripe.Subscription.modify(stripe_id, cancel_at_period_end=cancel)
    _store(subscription, _account_to_dict(answer))
    db.commit()
    return subscription


def get_card(db: Session, user: User) -> dict[str, Any] | None:
    stripe, subscription = _managed(db, user)
    answer = _account_to_dict(
        stripe.Subscription.retrieve(
            subscription.stripe_subscription_id, expand=["default_payment_method"]
        )
    )
    return (answer.get("default_payment_method") or {}).get("card")


def start_card_change(db: Session, user: User) -> CardForm:
    """An unpaid renewal is paid with the new card. Otherwise the card is only saved."""
    stripe, subscription = _managed(db, user)
    if is_payment_failed(subscription):
        answer = _account_to_dict(
            stripe.Subscription.retrieve(
                subscription.stripe_subscription_id, expand=[_INVOICE_WITH_SECRET]
            )
        )
        if (answer.get("latest_invoice") or {}).get("status") == "open" and _client_secret(answer):
            return CardForm(_client_secret(answer), "payment")
    intent = stripe.SetupIntent.create(
        customer=user.plus_customer_id, payment_method_types=["card"], usage="off_session"
    )
    return CardForm(intent.client_secret, "setup")


def finish_card_change(db: Session, user: User, setup_intent_id: str) -> None:
    stripe, subscription = _managed(db, user)
    intent = _account_to_dict(stripe.SetupIntent.retrieve(setup_intent_id))
    if intent.get("customer") != user.plus_customer_id or intent.get("status") != "succeeded":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="card_not_confirmed")
    stripe.Subscription.modify(
        subscription.stripe_subscription_id, default_payment_method=intent["payment_method"]
    )


def end_all_payments(db: Session, user: User) -> None:
    """Before an account is deleted: end every subscription and remove the cards at Stripe.

    Asks Stripe, not our copy, which can be behind. Any doubt raises, so the account stays.
    Safe to repeat. Stripe keeps the invoices and payments of a deleted customer.
    """
    customers = [found for found in (user.plus_customer_id, user.stripe_customer_id) if found]
    if not customers:
        return
    stripe = stripe_api()
    if stripe is None:
        if get_settings().simulate_payments:
            return
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="payments_unavailable")
    for customer_id in customers:
        try:
            customer = _account_to_dict(stripe.Customer.retrieve(customer_id))
        except stripe.InvalidRequestError as error:
            if error.code != "resource_missing":
                raise
            # A customer of other keys, such as test before live. A plan that still runs there
            # would go on charging, so only an account without one may go.
            if current_subscription(db, user.id) is not None:
                raise HTTPException(
                    status.HTTP_503_SERVICE_UNAVAILABLE, detail="payments_unavailable"
                ) from None
            continue
        if customer.get("deleted"):
            continue
        # Deleting the customer ends active plans only. A first payment still open in another tab
        # belongs to an incomplete one.
        for subscription in _customer_subscriptions(stripe, customer_id):
            if subscription["status"] in LIVE_STATUSES | {"incomplete"}:
                stripe.Subscription.cancel(subscription["id"])
        stripe.Customer.delete(customer_id)


def handle_webhook(db: Session, event_type: str, data: dict[str, Any]) -> bool:
    """Apply a signed Stripe event. False when it is not about fbx Plus."""
    if event_type.startswith("customer.subscription."):
        subscription_id, metadata = data.get("id"), data.get("metadata")
    elif event_type in ("invoice.paid", "invoice.payment_failed"):
        details = (data.get("parent") or {}).get("subscription_details") or {}
        subscription_id, metadata = details.get("subscription"), details.get("metadata")
    else:
        return False
    metadata = metadata or {}
    if metadata.get("fbx_checkout_kind") != CHECKOUT_KIND or not subscription_id:
        return False

    user = _lock_user(db, metadata.get("fbx_user_id"))
    if user is None:
        return True
    # Stripe repeats and reorders events, so store what the subscription is now, not what the event says.
    answer = _account_to_dict(stripe_api().Subscription.retrieve(subscription_id))
    subscription = db.get(PlusSubscription, subscription_id)
    if subscription is None:
        subscription = PlusSubscription(stripe_subscription_id=subscription_id, user_id=user.id)
        db.add(subscription)
    _store(subscription, answer)
    db.commit()

    if event_type == "invoice.paid" and data.get("amount_paid"):
        send_payment_received(db, user, subscription, data)
    elif event_type == "invoice.payment_failed" and data.get("billing_reason") == "subscription_cycle":
        send_payment_failed(db, user, subscription, data)
    elif subscription.cancel_at_period_end and subscription.status in ("active", "trialing"):
        send_cancelled(db, user, subscription, answer.get("canceled_at"))
    return True


def create_test_prices() -> dict[Interval, str]:
    """Create or reuse the test product and its two prices. Refuses a live key."""
    stripe = stripe_api()
    if stripe is None or not get_settings().stripe_secret_key.startswith(("sk_test_", "rk_test_")):
        raise ValueError("Set STRIPE_SECRET_KEY to a Stripe test key first.")
    try:
        stripe.Product.retrieve(PRODUCT_ID)
    except stripe.InvalidRequestError:
        stripe.Product.create(id=PRODUCT_ID, name="fbx Plus")
    prices: dict[Interval, str] = {}
    for interval, cents in PRICE_CENTS.items():
        lookup_key = f"{PRODUCT_ID}_{interval}"
        found = stripe.Price.list(lookup_keys=[lookup_key], active=True, limit=1).data
        price = found[0] if found else stripe.Price.create(
            product=PRODUCT_ID,
            unit_amount=cents,
            currency=CURRENCY.lower(),
            recurring={"interval": interval},
            lookup_key=lookup_key,
        )
        _assert_price(stripe, price.id, interval)
        prices[interval] = price.id
    return prices


def _ensure_customer(db: Session, stripe: Any, user: User) -> str:
    known = user.plus_customer_id
    if known and _customer_exists(stripe, known):
        return known
    # Two first checkouts at once must end up on the same customer.
    _lock_buyer(db, user.id)
    if user.plus_customer_id == known:
        # Stripe repeats the answer of a used key, so a replacement needs its own.
        replaces = f"-after-{known}" if known else ""
        # No e-mail address on purpose: fbx writes to the member, Stripe must not.
        customer = stripe.Customer.create(
            metadata={"fbx_uid": user.id, "fbx_checkout_kind": CHECKOUT_KIND},
            idempotency_key=f"fbx-plus-customer-{user.id}{replaces}",
        )
        user.plus_customer_id = customer.id
        db.commit()
    return user.plus_customer_id


def _customer_exists(stripe: Any, customer_id: str) -> bool:
    """False when it was deleted in Stripe or belongs to other keys, such as test before live."""
    try:
        return not _account_to_dict(stripe.Customer.retrieve(customer_id)).get("deleted")
    except stripe.InvalidRequestError as error:
        if error.code == "resource_missing":
            return False
        raise


def _lock_user(db: Session, user_id: str | None) -> User | None:
    if not user_id:
        return None
    return db.get(User, user_id, with_for_update={"key_share": True}, populate_existing=True)


def _lock_buyer(db: Session, user_id: str) -> None:
    """Another tab can close the account while this one waits. Then nothing may be sold to it."""
    user = _lock_user(db, user_id)
    if user is None or user.status != UserStatus.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="not_authenticated")


def _managed(db: Session, user: User) -> tuple[Any, PlusSubscription]:
    subscription = current_subscription(db, user.id)
    if subscription is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no_plus")
    stripe = stripe_api()
    if stripe is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="plus_unavailable")
    return stripe, subscription


def _customer_subscriptions(stripe: Any, customer_id: str) -> list[dict[str, Any]]:
    found = stripe.Subscription.list(
        customer=customer_id, status="all", limit=100, expand=[f"data.{_INVOICE_WITH_SECRET}"]
    )
    return [_account_to_dict(item) for item in found.data]


def _assert_price(stripe: Any, price: str, interval: Interval) -> None:
    """The page shows PRICE_CENTS. Refuse to charge anything else."""
    answer = _account_to_dict(stripe.Price.retrieve(price))
    actual = (answer["currency"], answer["unit_amount"], (answer.get("recurring") or {}).get("interval"))
    if actual != (CURRENCY.lower(), PRICE_CENTS[interval], interval):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="plus_price_mismatch")


def _price(subscription: dict[str, Any]) -> dict[str, Any]:
    return subscription["items"]["data"][0]["price"]


def _client_secret(subscription: dict[str, Any]) -> str | None:
    invoice = subscription.get("latest_invoice") or {}
    return (invoice.get("confirmation_secret") or {}).get("client_secret")


def _store(row: PlusSubscription, subscription: dict[str, Any]) -> None:
    for field, value in _fields(subscription).items():
        setattr(row, field, value)


def _fields(subscription: dict[str, Any]) -> dict[str, Any]:
    cancel_at = subscription.get("cancel_at")
    period_end = subscription["items"]["data"][0].get("current_period_end")
    return {
        "interval": _price(subscription)["recurring"]["interval"],
        "status": subscription["status"],
        "current_period_end": parse_period_end(cancel_at or period_end),
        "cancel_at_period_end": bool(subscription.get("cancel_at_period_end") or cancel_at),
    }
