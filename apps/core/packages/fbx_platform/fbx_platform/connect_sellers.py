"""Sellers: one Stripe connected account per business, sandbox only. Every screen is on the fbx site."""

from __future__ import annotations

import re
import uuid
from typing import Any, Literal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from stripe import StripeClient

from fbx_platform.config import get_settings
from fbx_platform.models import Business, ConnectSeller, User
from fbx_platform.stripe_service import STRIPE_API_VERSION

EntityType = Literal["individual", "company"]

VAT_RATES_BPS = (0, 260, 380, 810)
_UID_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4)
_POSTAL = re.compile(r"[1-9][0-9]{3}")

_NO_STRIPE_LOGIN = {
    "disable_stripe_user_authentication": True,
    "external_account_collection": True,
}
_SESSION_COMPONENTS: dict[str, Any] = {
    "account_onboarding": {"enabled": True, "features": _NO_STRIPE_LOGIN},
    "account_management": {"enabled": True, "features": _NO_STRIPE_LOGIN},
    "notification_banner": {"enabled": True, "features": _NO_STRIPE_LOGIN},
    "payments": {
        "enabled": True,
        "features": {
            "refund_management": False,
            "dispute_management": False,
            "capture_payments": False,
            "destination_on_behalf_of_charge_management": False,
        },
    },
    "payouts": {
        "enabled": True,
        "features": {
            **_NO_STRIPE_LOGIN,
            "instant_payouts": False,
            "standard_payouts": False,
            "edit_payout_schedule": False,
        },
    },
}


def connect_ready() -> bool:
    settings = get_settings()
    return bool(
        (settings.stripe_secret_key or "").startswith("sk_test_")
        and (settings.stripe_publishable_key or "").startswith("pk_test_")
        and settings.stripe_connect_webhook_secret
    )


def connect_client() -> StripeClient:
    """The only way to Stripe for sellers: test keys only, and only if webhooks can report back."""
    if not connect_ready():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="sellers_unavailable")
    return StripeClient(get_settings().stripe_secret_key, stripe_version=STRIPE_API_VERSION)


def ticket_client() -> StripeClient:
    settings = get_settings()
    if not connect_ready() or not settings.stripe_webhook_secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="sellers_unavailable")
    return StripeClient(settings.stripe_secret_key, stripe_version=STRIPE_API_VERSION)


def normalize_uid(value: str) -> str:
    compact = re.sub(r"[\s.\-]", "", value).upper()
    if not re.fullmatch(r"CHE[0-9]{9}", compact):
        raise ValueError("invalid_uid")
    n = [int(c) for c in compact[3:]]
    check = 11 - sum(w * d for w, d in zip(_UID_WEIGHTS, n)) % 11
    if check == 10 or check % 11 != n[8]:
        raise ValueError("invalid_uid")
    return f"CHE-{compact[3:6]}.{compact[6:9]}.{compact[9:]}"


def _blank(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def save_tax_details(
    db: Session,
    business: Business,
    *,
    legal_name: str | None,
    street: str | None,
    postal_code: str | None,
    city: str | None,
    uid: str | None,
    vat_rate_bps: int | None,
) -> Business:
    legal_name = _blank(legal_name)
    street = _blank(street)
    postal_code = _blank(postal_code)
    city = _blank(city)
    uid = _blank(uid)
    address = (street, postal_code, city)
    if any(address) and not all(address):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="address_incomplete")
    if postal_code is not None and not _POSTAL.fullmatch(postal_code):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="address_incomplete")
    if uid is not None:
        try:
            uid = normalize_uid(uid)
        except ValueError:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="invalid_uid") from None
    if vat_rate_bps is not None:
        if vat_rate_bps not in VAT_RATES_BPS:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="tax_details_incomplete")
        if not (legal_name and street and postal_code and city and uid):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="tax_details_incomplete")
    business.legal_name = legal_name
    business.street = street
    business.postal_code = postal_code
    business.city = city
    business.uid = uid
    business.vat_rate_bps = vat_rate_bps
    db.commit()
    db.refresh(business)
    return business


def selling_business(db: Session, user_id: str) -> Business | None:
    """The business that already sells, otherwise the oldest one."""
    return db.scalar(
        select(Business)
        .outerjoin(ConnectSeller, ConnectSeller.business_id == Business.id)
        .where(Business.owner_id == user_id)
        .order_by(ConnectSeller.business_id.is_(None), Business.created_at)
        .limit(1)
    )


def start_selling(
    db: Session, client: StripeClient, user: User, title: str, entity_type: EntityType
) -> ConnectSeller:
    if user.email_verified_at is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="email_not_verified")
    # Two clicks at once must end up on the same business.
    db.get(User, user.id, with_for_update={"key_share": True}, populate_existing=True)
    business = selling_business(db, user.id)
    if business is None:
        business = Business(owner_id=user.id, title=title, email=user.email)
        db.add(business)
    if business.entity_type is None:
        business.entity_type = entity_type
    # Saved before Stripe is called: a retry has to send the same values with the same key.
    db.commit()
    return _open_account(db, client, business.id)


def create_account_session(client: StripeClient, seller: ConnectSeller) -> str:
    session = client.v1.account_sessions.create(
        {"account": seller.stripe_account_id, "components": _SESSION_COMPONENTS}
    )
    return session.client_secret


def handle_webhook(db: Session, event: dict[str, Any]) -> None:
    # Not the v1 account.updated: it arrives seconds before the v2 account read below has changed.
    if not event["type"].startswith("v2.core.account"):
        return
    # Locked before the read, so of two events at once the later read is the one that stays.
    seller = db.scalar(
        select(ConnectSeller)
        .where(ConnectSeller.stripe_account_id == event["related_object"]["id"])
        .with_for_update()
    )
    if seller is None:
        return
    _read_state(connect_client(), seller)
    db.commit()


def _open_account(db: Session, client: StripeClient, business_id: uuid.UUID) -> ConnectSeller:
    """Safe to repeat: the lock and the idempotency key lead every attempt to the same account."""
    business = db.get(Business, business_id, with_for_update=True, populate_existing=True)
    seller = db.get(ConnectSeller, business_id)
    if seller is not None:
        db.commit()
        return seller
    account = client.v2.core.accounts.create(
        {
            "contact_email": business.email,
            "display_name": business.title,
            "dashboard": "none",
            "identity": {"country": "ch", "entity_type": business.entity_type},
            "configuration": {
                "merchant": {"capabilities": {"card_payments": {"requested": True}}},
                "recipient": {
                    "capabilities": {"stripe_balance": {"stripe_transfers": {"requested": True}}}
                },
            },
            "defaults": {
                "currency": "chf",
                "responsibilities": {
                    "fees_collector": "application",
                    "losses_collector": "application",
                },
            },
        },
        {"idempotency_key": f"fbx-seller-{business_id}"},
    )
    # Not client.v1.balance_settings: its typed reply crashes on the null map Stripe really sends.
    client.raw_request(
        "post",
        "/v1/balance_settings",
        payments={"payouts": {"schedule": {"interval": "manual"}}},
        stripe_account=account.id,
    )
    seller = ConnectSeller(business_id=business_id, stripe_account_id=account.id)
    _read_state(client, seller)
    db.add(seller)
    db.commit()
    return seller


def _read_state(client: StripeClient, seller: ConnectSeller) -> None:
    """Events repeat and arrive out of order, so store what the account is now."""
    account = client.v2.core.accounts.retrieve(
        seller.stripe_account_id,
        {"include": ["configuration.merchant", "configuration.recipient", "requirements"]},
    ).to_dict()
    merchant = account["configuration"]["merchant"]["capabilities"]
    recipient = account["configuration"]["recipient"]["capabilities"]
    summary = (account.get("requirements") or {}).get("summary") or {}
    seller.card_payments_status = merchant["card_payments"]["status"]
    seller.transfers_status = recipient["stripe_balance"]["stripe_transfers"]["status"]
    seller.requirements_status = (summary.get("minimum_deadline") or {}).get("status")
