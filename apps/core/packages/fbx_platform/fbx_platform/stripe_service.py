"""Stripe integration — optional; stubs when STRIPE_SECRET_KEY is unset."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status

from fbx_platform.config import get_settings

# Newer versions (endive) break the fbx Plus card change. A code constant, so no .env can move it.
STRIPE_API_VERSION = "2026-05-27.dahlia"


class AccountsV2UnavailableError(Exception):
    """Raised when the platform Stripe account does not have Accounts v2 enabled."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


@dataclass(frozen=True)
class ConnectAccountStatus:
    charges_enabled: bool
    onboarding_complete: bool
    requirements_due: list[str]
    payouts_enabled: bool = False


def stripe_api():
    """Stripe with any key. Only fbx Plus may take real money, so everything else uses `_stripe_module`."""
    settings = get_settings()
    if not settings.stripe_enabled:
        return None
    import stripe

    stripe.api_key = settings.stripe_secret_key
    stripe.api_version = STRIPE_API_VERSION
    return stripe


def _refuse_real_or_free_payments() -> None:
    """Partner, business and ticket payments were never prepared for real money.

    Without a key they are simulated and count as paid, so a server must refuse them too.
    """
    settings = get_settings()
    if settings.stripe_enabled:
        allowed = settings.stripe_secret_key.startswith(("sk_test_", "rk_test_"))
    else:
        allowed = settings.simulate_payments
    if not allowed:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="payments_unavailable")


def _stripe_module():
    _refuse_real_or_free_payments()
    return stripe_api()


def _stripe_client_v2():
    _refuse_real_or_free_payments()
    settings = get_settings()
    if not settings.stripe_enabled:
        return None
    import stripe

    return stripe.StripeClient(settings.stripe_secret_key, stripe_version=STRIPE_API_VERSION)


def _account_to_dict(account: Any) -> dict[str, Any]:
    if isinstance(account, dict):
        return account
    if hasattr(account, "to_dict"):
        return account.to_dict()
    return dict(account)


def _accounts_v2_unavailable(exc: Exception) -> bool:
    import stripe as stripe_mod

    message = str(exc).lower()
    if isinstance(exc, stripe_mod.InvalidRequestError):
        message = (getattr(exc, "user_message", None) or str(exc)).lower()
    return "accounts v2" in message and "not enabled" in message


def is_v1_connect_mode(onboarding_mode: str | None) -> bool:
    return onboarding_mode in ("v1_express", "hosted")


def parse_connect_merchant_status(account: dict[str, Any]) -> ConnectAccountStatus:
    """Derive Connect readiness from a v2 Account object (or v1 account.updated payload)."""
    configuration = account.get("configuration") or {}
    merchant = configuration.get("merchant") or {}
    capabilities = merchant.get("capabilities") or {}
    card_payments = capabilities.get("card_payments") or {}

    card_status = card_payments.get("status")
    charges_enabled = card_status == "active"

    # v1 account.updated fallback
    if not charges_enabled and account.get("charges_enabled") is True:
        charges_enabled = True

    requirements_due: list[str] = []
    requirements = account.get("requirements") or {}
    entries = requirements.get("entries") or []
    for entry in entries:
        entry_status = entry.get("status")
        if entry_status in ("currently_due", "past_due"):
            reference = entry.get("reference") or {}
            path = reference.get("path")
            if path:
                requirements_due.append(str(path))

    summary = requirements.get("summary") or {}
    minimum_deadline = summary.get("minimum_deadline") or {}
    deadline_status = minimum_deadline.get("status")

    # v1 fallback
    details_submitted = account.get("details_submitted")
    payouts_enabled = account.get("payouts_enabled")

    if configuration.get("merchant"):
        onboarding_complete = charges_enabled and deadline_status not in (
            "past_due",
            "currently_due",
        )
    else:
        onboarding_complete = bool(charges_enabled and details_submitted and payouts_enabled)

    payouts_enabled = bool(account.get("payouts_enabled"))
    if merchant := configuration.get("merchant"):
        payout_caps = (merchant.get("capabilities") or {}).get("transfers") or {}
        if payout_caps.get("status") == "active":
            payouts_enabled = True

    return ConnectAccountStatus(
        charges_enabled=charges_enabled,
        onboarding_complete=onboarding_complete,
        requirements_due=requirements_due,
        payouts_enabled=payouts_enabled,
    )


def create_payment_intent(
    *,
    amount_cents: int,
    currency: str = "usd",
    metadata: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Create a PaymentIntent for Flutter mobile PaymentSheet (legacy paid events)."""
    stripe = _stripe_module()
    if stripe is None:
        secret = f"pi_stub_{uuid.uuid4().hex}_secret_stub"
        return {"id": f"pi_stub_{uuid.uuid4().hex}", "client_secret": secret}

    intent = stripe.PaymentIntent.create(
        amount=amount_cents,
        currency=currency,
        automatic_payment_methods={"enabled": True},
        metadata=metadata or {},
    )
    return {"id": intent.id, "client_secret": intent.client_secret}


def ensure_customer(stripe_customer_id: str | None, email: str | None, uid: str) -> str:
    stripe = _stripe_module()
    if stripe is None:
        return f"stub_cus_{uid}"

    if stripe_customer_id:
        return stripe_customer_id

    customer = stripe.Customer.create(email=email, metadata={"fbx_uid": uid})
    return customer.id


_STUB_CHECKOUT_SESSIONS: dict[str, dict[str, Any]] = {}


def create_checkout_session(
    *,
    customer_id: str,
    price_id: str | None,
    amount_cents: int | None,
    mode: str,
    return_url: str,
    metadata: dict[str, str],
    connect_account_id: str | None = None,
    application_fee_cents: int | None = None,
) -> dict[str, Any]:
    stripe = _stripe_module()
    settings = get_settings()
    if stripe is None:
        session_id = f"cs_test_{uuid.uuid4().hex}"
        stub_session: dict[str, Any] = {
            "id": session_id,
            "status": "complete",
            "payment_status": "paid",
            "metadata": dict(metadata),
            "customer": customer_id,
            "amount_total": amount_cents or 0,
        }
        if mode == "subscription":
            stub_session["subscription"] = f"sub_stub_{session_id}"
        _STUB_CHECKOUT_SESSIONS[session_id] = stub_session
        return {
            "id": session_id,
            "client_secret": f"cs_test_secret_{uuid.uuid4().hex}",
            "url": f"{return_url}&session_id={session_id}&stub=1",
        }

    line_items: list[dict[str, Any]]
    if price_id:
        line_items = [{"price": price_id, "quantity": 1}]
    elif mode == "payment":
        line_items = [
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": amount_cents or 0,
                    "product_data": {
                        "name": metadata.get("product_name", "FBX Event ticket"),
                    },
                },
                "quantity": 1,
            }
        ]
    else:
        line_items = [
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": amount_cents or 0,
                    "recurring": {"interval": "month"},
                    "product_data": {"name": metadata.get("product_name", "FBX Subscription")},
                },
                "quantity": 1,
            }
        ]

    params: dict[str, Any] = {
        "customer": customer_id,
        "mode": mode,
        "ui_mode": "embedded",
        "return_url": return_url,
        "line_items": line_items,
        "metadata": metadata,
    }

    create_kwargs: dict[str, Any] = {}
    if connect_account_id and mode == "subscription":
        params["subscription_data"] = {
            "application_fee_percent": settings.stripe_connect_application_fee_percent,
        }
        create_kwargs["stripe_account"] = connect_account_id
    elif connect_account_id and mode == "payment":
        fee_cents = application_fee_cents or 0
        if fee_cents > 0:
            params["payment_intent_data"] = {"application_fee_amount": fee_cents}
        create_kwargs["stripe_account"] = connect_account_id

    session = stripe.checkout.Session.create(**params, **create_kwargs)
    return {
        "id": session.id,
        "client_secret": session.client_secret,
        "url": session.url,
    }


def list_checkout_sessions(*, customer_id: str, limit: int = 20) -> list[dict[str, Any]]:
    stripe = _stripe_module()
    if stripe is None:
        return []

    result = stripe.checkout.Session.list(customer=customer_id, limit=limit)
    data = result.get("data") if isinstance(result, dict) else getattr(result, "data", [])
    return [_account_to_dict(item) for item in data]


def retrieve_checkout_session(session_id: str) -> dict[str, Any]:
    stripe = _stripe_module()
    if stripe is None:
        stored = _STUB_CHECKOUT_SESSIONS.get(session_id)
        if stored is not None:
            return dict(stored)
        return {
            "id": session_id,
            "status": "complete",
            "payment_status": "paid",
            "metadata": {
                "fbx_checkout_kind": "platform_partner",
            },
            "subscription": f"sub_stub_{session_id}",
            "customer": "cus_stub",
        }

    session = stripe.checkout.Session.retrieve(session_id)
    return _account_to_dict(session)


def create_billing_portal_session(customer_id: str, return_url: str) -> dict[str, str]:
    stripe = _stripe_module()
    if stripe is None:
        return {"url": f"{return_url}?portal=stub"}

    session = stripe.billing_portal.Session.create(customer=customer_id, return_url=return_url)
    return {"url": session.url}


def create_connect_account_v1(
    email: str,
    business_id: str,
    display_name: str,
    country: str,
) -> str:
    """Create a classic Express Connect account (v1 API)."""
    stripe = _stripe_module()
    if stripe is None:
        return f"acct_stub_{business_id}"

    account = stripe.Account.create(
        type="express",
        country=country.upper(),
        email=email,
        capabilities={
            "card_payments": {"requested": True},
            "transfers": {"requested": True},
        },
        business_profile={"name": display_name},
        metadata={"fbx_business_id": business_id},
    )
    return account.id


def create_connect_account_embedded(
    email: str,
    business_id: str,
    display_name: str,
) -> str:
    """Create a Stripe Connect Account v2 for embedded onboarding."""
    client = _stripe_client_v2()
    if client is None:
        return f"acct_stub_{business_id}"

    try:
        account = client.v2.core.accounts.create(
            params={
                "contact_email": email,
                "display_name": display_name,
                "dashboard": "express",
                "metadata": {"fbx_business_id": business_id},
                "configuration": {
                    "merchant": {
                        "capabilities": {
                            "card_payments": {"requested": True},
                            "transfers": {"requested": True},
                        },
                    },
                },
            },
        )
        return account.id
    except Exception as exc:
        if _accounts_v2_unavailable(exc):
            raise AccountsV2UnavailableError(str(exc)) from exc
        raise


def create_connect_account_with_fallback(
    email: str,
    business_id: str,
    display_name: str,
    country: str,
) -> tuple[str, str]:
    """Legacy helper — embedded-only; kept for internal callers."""
    account_id = create_connect_account_embedded(email, business_id, display_name)
    return account_id, "embedded"


def create_connect_account(email: str, business_id: str, display_name: str) -> str:
    """Create a Stripe Connect Account v2 with merchant configuration."""
    account_id, _mode = create_connect_account_with_fallback(
        email,
        business_id,
        display_name,
        country="US",
    )
    return account_id


def create_connect_onboarding_link_v1(account_id: str, return_url: str, refresh_url: str) -> str:
    stripe = _stripe_module()
    if stripe is None:
        return f"{return_url}?onboard=stub"

    link = stripe.AccountLink.create(
        account=account_id,
        refresh_url=refresh_url,
        return_url=return_url,
        type="account_onboarding",
    )
    return link.url


def create_connect_onboarding_link(
    account_id: str,
    return_url: str,
    refresh_url: str,
    *,
    onboarding_mode: str = "embedded",
) -> str:
    """Create a Stripe Connect onboarding link (v2 or v1 Express fallback)."""
    if is_v1_connect_mode(onboarding_mode):
        return create_connect_onboarding_link_v1(account_id, return_url, refresh_url)

    client = _stripe_client_v2()
    if client is None:
        return f"{return_url}?onboard=stub"

    try:
        link = client.v2.core.account_links.create(
            params={
                "account": account_id,
                "use_case": {
                    "type": "account_onboarding",
                    "account_onboarding": {
                        "configurations": ["merchant"],
                        "return_url": return_url,
                        "refresh_url": refresh_url,
                    },
                },
            },
        )
        return link.url
    except Exception as exc:
        if not _accounts_v2_unavailable(exc):
            raise
        return create_connect_onboarding_link_v1(account_id, return_url, refresh_url)


def retrieve_connect_account_v1(account_id: str) -> dict[str, Any] | None:
    stripe = _stripe_module()
    if stripe is None:
        return None

    account = stripe.Account.retrieve(account_id)
    return _account_to_dict(account)


def retrieve_connect_account(
    account_id: str,
    *,
    onboarding_mode: str = "embedded",
) -> dict[str, Any] | None:
    """Retrieve a Connect account (v2 embedded or v1 Express)."""
    if is_v1_connect_mode(onboarding_mode):
        return retrieve_connect_account_v1(account_id)

    client = _stripe_client_v2()
    if client is None:
        return None

    try:
        account = client.v2.core.accounts.retrieve(
            account_id,
            params={
                "include": ["configuration.merchant", "requirements"],
            },
        )
        return _account_to_dict(account)
    except Exception as exc:
        if not _accounts_v2_unavailable(exc):
            raise
        return retrieve_connect_account_v1(account_id)


def _get_connect_requirements_payload_v1(account_id: str) -> dict[str, Any]:
    account = retrieve_connect_account_v1(account_id)
    if account is None:
        return {
            "requirements_due": [],
            "requirements_entries": [],
            "minimum_deadline_status": None,
            "charges_enabled": False,
            "onboarding_complete": False,
        }

    status = parse_connect_merchant_status(account)
    requirements = account.get("requirements") or {}
    currently_due = requirements.get("currently_due") or []
    past_due = requirements.get("past_due") or []
    eventually_due = requirements.get("eventually_due") or []
    requirements_due = [str(item) for item in currently_due + past_due + eventually_due]
    return {
        "requirements_due": requirements_due,
        "requirements_entries": [],
        "minimum_deadline_status": None,
        "charges_enabled": status.charges_enabled,
        "onboarding_complete": status.onboarding_complete,
        "payouts_enabled": status.payouts_enabled,
        "fields": normalize_requirement_fields(requirements_due, []),
    }


def get_connect_account_status(
    account_id: str | None,
    *,
    db_onboarding_complete: bool = False,
    onboarding_mode: str = "embedded",
) -> ConnectAccountStatus:
    if not account_id:
        return ConnectAccountStatus(
            charges_enabled=False,
            onboarding_complete=False,
            requirements_due=[],
        )

    client = _stripe_client_v2()
    if client is None:
        return ConnectAccountStatus(
            charges_enabled=db_onboarding_complete,
            onboarding_complete=db_onboarding_complete,
            requirements_due=[],
        )

    account = retrieve_connect_account(account_id, onboarding_mode=onboarding_mode)
    if account is None:
        return ConnectAccountStatus(
            charges_enabled=db_onboarding_complete,
            onboarding_complete=db_onboarding_complete,
            requirements_due=[],
        )

    return parse_connect_merchant_status(account)


def get_connect_requirements_payload(
    account_id: str,
    *,
    onboarding_mode: str = "embedded",
) -> dict[str, Any]:
    """Full requirements snapshot for embedded wizard or v1 Express hosted flow."""
    if is_v1_connect_mode(onboarding_mode):
        return _get_connect_requirements_payload_v1(account_id)

    client = _stripe_client_v2()
    if client is None:
        return {
            "requirements_due": [],
            "requirements_entries": [],
            "minimum_deadline_status": "eventually_due",
            "charges_enabled": False,
            "onboarding_complete": False,
            "payouts_enabled": False,
            "fields": [],
        }

    try:
        account = client.v2.core.accounts.retrieve(
            account_id,
            params={
                "include": [
                    "configuration.merchant",
                    "requirements",
                    "identity",
                ],
            },
        )
    except Exception as exc:
        if not _accounts_v2_unavailable(exc):
            raise
        return _get_connect_requirements_payload_v1(account_id)

    data = _account_to_dict(account)
    status = parse_connect_merchant_status(data)
    requirements = data.get("requirements") or {}
    entries = requirements.get("entries") or []
    summary = requirements.get("summary") or {}
    minimum_deadline = summary.get("minimum_deadline") or {}
    return {
        "requirements_due": status.requirements_due,
        "requirements_entries": entries,
        "minimum_deadline_status": minimum_deadline.get("status"),
        "charges_enabled": status.charges_enabled,
        "onboarding_complete": status.onboarding_complete,
        "payouts_enabled": status.payouts_enabled,
        "fields": normalize_requirement_fields(status.requirements_due, entries),
    }


def update_connect_account_identity(account_id: str, params: dict[str, Any]) -> dict[str, Any]:
    client = _stripe_client_v2()
    if client is None:
        return get_connect_requirements_payload(account_id)

    account = client.v2.core.accounts.update(
        account_id,
        params=params,
    )
    return get_connect_requirements_payload(account.id)


def create_connect_person_token(account_id: str, person_params: dict[str, Any]) -> str:
    client = _stripe_client_v2()
    if client is None:
        return f"ptok_stub_{uuid.uuid4().hex}"

    token = client.v2.core.accounts.person_tokens.create(
        account_id,
        params=person_params,
    )
    return token.id


def upload_connect_file(
    *,
    file_bytes: bytes,
    filename: str,
    content_type: str,
    purpose: str = "identity_document",
) -> str:
    stripe = _stripe_module()
    if stripe is None:
        return f"file_stub_{uuid.uuid4().hex}"

    import stripe as stripe_mod

    uploaded = stripe_mod.File.create(
        file=(filename, file_bytes, content_type),
        purpose=purpose,
    )
    return uploaded.id


def normalize_requirement_fields(
    requirements_due: list[str],
    entries: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Map Stripe requirement paths to UI field descriptors."""
    entry_by_path: dict[str, dict[str, Any]] = {}
    for entry in entries:
        reference = entry.get("reference") or {}
        path = reference.get("path")
        if path:
            entry_by_path[str(path)] = entry

    fields: list[dict[str, Any]] = []
    for path in requirements_due:
        path_lower = path.lower()
        label = path.split(".")[-1].replace("_", " ").strip().title() or path
        field_type = "text"
        if "document" in path_lower:
            field_type = "document"
        elif "bank" in path_lower or "external_account" in path_lower:
            field_type = "bank"
        elif "tos" in path_lower or "terms" in path_lower:
            field_type = "terms"
        elif any(token in path_lower for token in ("dob", "birth", "date_of_birth")):
            field_type = "date"
        elif "email" in path_lower:
            field_type = "email"
        elif "phone" in path_lower:
            field_type = "phone"
        elif any(
            token in path_lower
            for token in ("address", "city", "postal", "state", "zip", "line1", "line2")
        ):
            field_type = "address"
        elif any(token in path_lower for token in ("ssn", "id_number", "tax", "ein")):
            field_type = "sensitive"
        elif "person" in path_lower or "representative" in path_lower:
            field_type = "person"

        entry = entry_by_path.get(path, {})
        fields.append(
            {
                "path": path,
                "label": label,
                "type": field_type,
                "required": entry.get("status") in ("currently_due", "past_due", None),
            }
        )
    return fields


def attach_connect_person(
    account_id: str,
    person_token_id: str,
    *,
    relationship: dict[str, Any] | None = None,
) -> dict[str, Any]:
    client = _stripe_client_v2()
    if client is None:
        return get_connect_requirements_payload(account_id)

    params: dict[str, Any] = {"person_token": person_token_id}
    if relationship:
        params["relationship"] = relationship
    try:
        client.v2.core.accounts.persons.create(
            account_id,
            params=params,
        )
    except AttributeError:
        update_connect_account_identity(
            account_id,
            {"persons": [{"person_token": person_token_id, **({"relationship": relationship} if relationship else {})}]},
        )
    return get_connect_requirements_payload(account_id)


def attach_connect_documents(
    account_id: str,
    *,
    target: str,
    front_file_id: str,
    back_file_id: str | None = None,
) -> dict[str, Any]:
    documents: dict[str, Any] = {"front": front_file_id}
    if back_file_id:
        documents["back"] = back_file_id

    identity: dict[str, Any]
    if target == "representative":
        identity = {
            "business_details": {
                "documents": {
                    "primary_verification": documents,
                }
            }
        }
    else:
        identity = {
            "individual": {
                "documents": {
                    "primary_verification": documents,
                }
            }
        }

    return update_connect_account_identity(account_id, {"identity": identity})


def accept_connect_tos(account_id: str, *, ip: str | None = None) -> dict[str, Any]:
    attestations: dict[str, Any] = {
        "terms_of_service": {
            "account": {"shown_and_accepted": True},
        }
    }
    if ip:
        attestations["terms_of_service"]["account"]["ip"] = ip

    return update_connect_account_identity(
        account_id,
        {"identity": {"attestations": attestations}},
    )


def complete_connect_bank(
    account_id: str,
    fc_account_id: str,
    *,
    country: str = "US",
) -> dict[str, Any]:
    stripe = _stripe_module()
    if stripe is None:
        return get_connect_requirements_payload(account_id)

    stripe.Account.create_external_account(
        account_id,
        external_account={
            "object": "bank_account",
            "country": country.upper(),
            "currency": "usd",
            "financial_connections_account": fc_account_id,
        },
    )
    return get_connect_requirements_payload(account_id)


def create_connect_bank_session(
    account_id: str,
    *,
    country: str = "US",
    return_url: str | None = None,
) -> dict[str, str]:
    """Financial Connections session for payout bank (platform collects for connected account)."""
    stripe = _stripe_module()
    if stripe is None:
        secret = f"fcsess_stub_{uuid.uuid4().hex}_secret_stub"
        return {"client_secret": secret, "id": f"fcsess_stub_{uuid.uuid4().hex}"}

    params: dict[str, Any] = {
        "account_holder": {"type": "account", "account": account_id},
        "permissions": ["payment_method", "balances"],
        "filters": {"countries": [country.upper()]},
    }
    if return_url:
        params["return_url"] = return_url

    session = stripe.financial_connections.Session.create(**params)
    return {"client_secret": session.client_secret, "id": session.id}


def create_express_dashboard_link(account_id: str) -> str:
    stripe = _stripe_module()
    if stripe is None:
        return "https://dashboard.stripe.com/test/connect/accounts/express/stub"

    link = stripe.Account.create_login_link(account_id)
    return link.url


def submit_embedded_connect(account_id: str, account_token: str | None = None) -> dict[str, Any]:
    client = _stripe_client_v2()
    if client is None:
        return {
            "requirements_due": [],
            "onboarding_complete": True,
            "charges_enabled": True,
        }

    params: dict[str, Any] = {}
    if account_token:
        params["account_token"] = account_token

    client.v2.core.accounts.update(
        account_id,
        params=params,
    )
    return get_connect_requirements_payload(account_id)


def create_product_and_price(
    name: str,
    description: str,
    amount_cents: int,
    interval: str = "month",
    connect_account_id: str | None = None,
) -> tuple[str, str]:
    stripe = _stripe_module()
    if stripe is None:
        pid = f"prod_stub_{uuid.uuid4().hex}"
        prid = f"price_stub_{uuid.uuid4().hex}"
        return pid, prid

    kwargs: dict[str, Any] = {}
    if connect_account_id:
        kwargs["stripe_account"] = connect_account_id

    product = stripe.Product.create(name=name, description=description, **kwargs)
    price = stripe.Price.create(
        product=product.id,
        unit_amount=amount_cents,
        currency="usd",
        recurring={"interval": interval},
        **kwargs,
    )
    return product.id, price.id


def verify_webhook_event(
    payload: bytes, sig_header: str | None, secret: str | None
) -> dict[str, Any] | None:
    """The event, or None unless it carries a valid signature made with this secret."""
    if not secret or not sig_header:
        return None
    import stripe

    try:
        stripe.WebhookSignature.verify_header(
            payload.decode(errors="replace"), sig_header, secret, stripe.Webhook.DEFAULT_TOLERANCE
        )
    except stripe.SignatureVerificationError:
        return None
    return json.loads(payload)


def parse_period_end(timestamp: int | None) -> datetime | None:
    if timestamp is None:
        return None
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


def map_stripe_subscription_status(status: str) -> str:
    mapping = {
        "active": "active",
        "canceled": "canceled",
        "past_due": "past_due",
        "incomplete": "incomplete",
        "trialing": "trialing",
        "unpaid": "past_due",
    }
    return mapping.get(status, "incomplete")


def get_connect_account_balance(connect_account_id: str) -> dict[str, int]:
    """Stripe Connect balance for a connected account (available + pending, USD)."""
    stripe = _stripe_module()
    if stripe is None:
        return {"available_cents": 12_500, "pending_cents": 3_200}

    balance = stripe.Balance.retrieve(stripe_account=connect_account_id)
    balance_dict = _account_to_dict(balance)

    def _sum_usd(entries: list[Any]) -> int:
        total = 0
        for entry in entries:
            item = _account_to_dict(entry) if not isinstance(entry, dict) else entry
            if (item.get("currency") or "").lower() == "usd":
                total += int(item.get("amount") or 0)
        return total

    available = _sum_usd(balance_dict.get("available") or [])
    pending = _sum_usd(balance_dict.get("pending") or [])
    return {"available_cents": available, "pending_cents": pending}


def get_default_payment_method(customer_id: str) -> dict[str, Any] | None:
    stripe = _stripe_module()
    if stripe is None:
        return {"brand": "visa", "last4": "4242", "exp_month": 12, "exp_year": 2030}

    customer = stripe.Customer.retrieve(
        customer_id,
        expand=["invoice_settings.default_payment_method"],
    )
    customer_dict = _account_to_dict(customer)
    default_pm = (customer_dict.get("invoice_settings") or {}).get("default_payment_method")
    if not default_pm:
        return None
    if isinstance(default_pm, str):
        pm = stripe.PaymentMethod.retrieve(default_pm)
        default_pm = _account_to_dict(pm)
    card = default_pm.get("card") or {}
    return {
        "brand": card.get("brand"),
        "last4": card.get("last4"),
        "exp_month": card.get("exp_month"),
        "exp_year": card.get("exp_year"),
    }


def list_customer_invoices(
    customer_id: str,
    *,
    limit: int = 20,
    starting_after: str | None = None,
) -> tuple[list[dict[str, Any]], bool]:
    stripe = _stripe_module()
    if stripe is None:
        now = datetime.now(tz=timezone.utc)
        return (
            [
                {
                    "id": "in_stub_1",
                    "number": "STUB-0001",
                    "status": "paid",
                    "amount_due": 3900,
                    "currency": "usd",
                    "created": int(now.timestamp()),
                    "hosted_invoice_url": None,
                    "invoice_pdf": None,
                }
            ],
            False,
        )

    params: dict[str, Any] = {"customer": customer_id, "limit": limit}
    if starting_after:
        params["starting_after"] = starting_after
    result = stripe.Invoice.list(**params)
    items = [_account_to_dict(inv) for inv in result.data]
    return items, bool(result.has_more)


def create_setup_intent(customer_id: str) -> dict[str, str]:
    stripe = _stripe_module()
    if stripe is None:
        return {"client_secret": f"seti_stub_secret_{uuid.uuid4().hex}"}

    intent = stripe.SetupIntent.create(
        customer=customer_id,
        payment_method_types=["card"],
        usage="off_session",
    )
    return {"client_secret": intent.client_secret}


def cancel_stripe_subscription(
    subscription_id: str,
    *,
    at_period_end: bool = True,
    stripe_account: str | None = None,
) -> dict[str, Any]:
    stripe = _stripe_module()
    if stripe is None:
        return {"id": subscription_id, "status": "canceled", "cancel_at_period_end": at_period_end}

    kwargs: dict[str, Any] = {}
    if stripe_account:
        kwargs["stripe_account"] = stripe_account
    if at_period_end:
        sub = stripe.Subscription.modify(
            subscription_id,
            cancel_at_period_end=True,
            **kwargs,
        )
    else:
        sub = stripe.Subscription.cancel(subscription_id, **kwargs)
    return _account_to_dict(sub)
