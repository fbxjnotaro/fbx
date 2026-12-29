"""Embedded Stripe Connect onboarding (Accounts v2 only)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_owned_business
from apps.fbx_api.schemas import (
    ConnectAcceptTosRequest,
    ConnectBankCompleteRequest,
    ConnectBankSessionResponse,
    ConnectConfigResponse,
    ConnectDocumentsRequest,
    ConnectFieldDescriptor,
    ConnectHostedFallbackResponse,
    ConnectInitRequest,
    ConnectInitResponse,
    ConnectPersonRequest,
    ConnectPersonTokenRequest,
    ConnectPersonTokenResponse,
    ConnectRequirementsResponse,
    ConnectSubmitResponse,
    ConnectUpdateIdentityRequest,
)
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.models import Business
from fbx_platform.stripe_service import (
    STRIPE_API_VERSION,
    AccountsV2UnavailableError,
    accept_connect_tos,
    attach_connect_documents,
    attach_connect_person,
    complete_connect_bank,
    create_connect_account_embedded,
    create_connect_bank_session,
    create_connect_person_token,
    get_connect_account_status,
    get_connect_requirements_payload,
    submit_embedded_connect,
    update_connect_account_identity,
    upload_connect_file,
)
from fbx_platform.subscription_service import assert_business_verified

router = APIRouter(prefix="/businesses/{business_id}/connect", tags=["connect-embedded"])


def _wizard_step(requirements_due: list[str], *, has_country: bool) -> int:
    if not has_country:
        return 0
    if not requirements_due:
        return 7

    lowered = [item.lower() for item in requirements_due]
    if any("document" in item for item in lowered):
        return 4
    if any("bank" in item or "external_account" in item for item in lowered):
        return 5
    if any("tos" in item or "terms" in item for item in lowered):
        return 6
    if any("person" in item or "representative" in item for item in lowered):
        return 2
    if any("identity.business" in item or "defaults" in item for item in lowered):
        return 1
    return 3


def _field_models(fields: list[dict]) -> list[ConnectFieldDescriptor]:
    return [ConnectFieldDescriptor(**field) for field in fields]


def _requirements_response(business: Business, account_id: str | None) -> ConnectRequirementsResponse:
    if not account_id:
        return ConnectRequirementsResponse(
            account_id=None,
            requirements_due=[],
            requirements_entries=[],
            fields=[],
            minimum_deadline_status=None,
            wizard_step=0,
            charges_enabled=False,
            payouts_enabled=False,
            onboarding_complete=False,
        )

    payload = get_connect_requirements_payload(account_id, onboarding_mode="embedded")
    step = _wizard_step(payload["requirements_due"], has_country=bool(business.country))
    if payload.get("onboarding_complete"):
        step = 8

    return ConnectRequirementsResponse(
        account_id=account_id,
        requirements_due=payload["requirements_due"],
        requirements_entries=payload.get("requirements_entries") or [],
        fields=_field_models(payload.get("fields") or []),
        minimum_deadline_status=payload.get("minimum_deadline_status"),
        wizard_step=step,
        charges_enabled=payload.get("charges_enabled", False),
        payouts_enabled=payload.get("payouts_enabled", False),
        onboarding_complete=payload.get("onboarding_complete", False),
        onboarding_mode="embedded",
    )


def _assert_embedded_initialized(business: Business) -> None:
    if not business.stripe_connect_account_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Connect not initialized")


@router.get("/config", response_model=ConnectConfigResponse)
def connect_config() -> ConnectConfigResponse:
    settings = get_settings()
    token_mode = "publishable" if settings.stripe_secret_key and settings.stripe_secret_key.startswith(
        "sk_live_"
    ) else "secret"
    return ConnectConfigResponse(
        publishable_key=settings.stripe_publishable_key,
        stripe_api_version=STRIPE_API_VERSION,
        token_mode=token_mode,
    )


@router.post("/init", response_model=ConnectInitResponse)
def connect_init(
    body: ConnectInitRequest,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectInitResponse:
    assert_business_verified(business)

    business.country = body.country.upper()
    business.entity_type = body.entity_type
    business.connect_onboarding_mode = "embedded"
    business.connect_wizard_step = 0

    try:
        if not business.stripe_connect_account_id:
            business.stripe_connect_account_id = create_connect_account_embedded(
                business.email,
                str(business.id),
                business.title,
            )

        identity: dict = {
            "entity_type": body.entity_type,
            "country": body.country.upper(),
        }
        update_connect_account_identity(
            business.stripe_connect_account_id,
            {
                "identity": identity,
                "defaults": {"currency": body.currency.lower()},
            },
        )
    except AccountsV2UnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Stripe Accounts v2 is not enabled for this platform. "
                "Enable Accounts v2 in Stripe Dashboard → Connect settings, "
                "then retry. "
                f"Stripe: {exc.message}"
            ),
        ) from exc

    db.commit()
    db.refresh(business)

    req = _requirements_response(business, business.stripe_connect_account_id)
    business.connect_wizard_step = req.wizard_step
    db.commit()

    return ConnectInitResponse(
        account_id=business.stripe_connect_account_id,
        country=business.country,
        entity_type=business.entity_type,
        wizard_step=req.wizard_step,
        requirements_due=req.requirements_due,
        requirements_entries=req.requirements_entries,
        fields=req.fields,
        minimum_deadline_status=req.minimum_deadline_status,
        onboarding_mode="embedded",
    )


@router.get("/requirements", response_model=ConnectRequirementsResponse)
def connect_requirements(
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectRequirementsResponse:
    assert_business_verified(business)
    if not business.stripe_connect_account_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Call POST /connect/init first",
        )
    req = _requirements_response(business, business.stripe_connect_account_id)
    status_obj = get_connect_account_status(
        business.stripe_connect_account_id,
        db_onboarding_complete=business.connect_onboarding_complete,
        onboarding_mode="embedded",
    )
    if status_obj.onboarding_complete != business.connect_onboarding_complete:
        business.connect_onboarding_complete = status_obj.onboarding_complete
        business.connect_wizard_step = req.wizard_step
        db.commit()
    return req


@router.patch("/identity", response_model=ConnectRequirementsResponse)
def connect_update_identity(
    body: ConnectUpdateIdentityRequest,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectRequirementsResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    params: dict = {}
    if body.identity is not None:
        params["identity"] = body.identity
    if body.display_name is not None:
        params["display_name"] = body.display_name
    if body.contact_email is not None:
        params["contact_email"] = body.contact_email

    update_connect_account_identity(business.stripe_connect_account_id, params)
    req = _requirements_response(business, business.stripe_connect_account_id)
    business.connect_wizard_step = req.wizard_step
    db.commit()
    return req


@router.post("/person-token", response_model=ConnectPersonTokenResponse)
def connect_person_token(
    body: ConnectPersonTokenRequest,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectPersonTokenResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    token_id = create_connect_person_token(business.stripe_connect_account_id, body.person)
    req = _requirements_response(business, business.stripe_connect_account_id)
    business.connect_wizard_step = req.wizard_step
    db.commit()
    return ConnectPersonTokenResponse(person_token_id=token_id, wizard_step=req.wizard_step)


@router.post("/person", response_model=ConnectRequirementsResponse)
def connect_attach_person(
    body: ConnectPersonRequest,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectRequirementsResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    relationship = body.relationship or {
        "representative": True,
        "executive": True,
        "title": "Representative",
    }
    attach_connect_person(
        business.stripe_connect_account_id,
        body.person_token_id,
        relationship=relationship,
    )
    req = _requirements_response(business, business.stripe_connect_account_id)
    business.connect_wizard_step = req.wizard_step
    db.commit()
    return req


@router.post("/files")
async def connect_upload_file(
    business: Business = Depends(get_owned_business),
    file: UploadFile = File(...),
) -> dict[str, str]:
    assert_business_verified(business)
    content = await file.read()
    file_id = upload_connect_file(
        file_bytes=content,
        filename=file.filename or "document.jpg",
        content_type=file.content_type or "application/octet-stream",
    )
    return {"file_id": file_id}


@router.post("/documents", response_model=ConnectRequirementsResponse)
def connect_attach_documents(
    body: ConnectDocumentsRequest,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectRequirementsResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    attach_connect_documents(
        business.stripe_connect_account_id,
        target=body.target,
        front_file_id=body.front_file_id,
        back_file_id=body.back_file_id,
    )
    req = _requirements_response(business, business.stripe_connect_account_id)
    business.connect_wizard_step = req.wizard_step
    db.commit()
    return req


@router.post("/bank-session", response_model=ConnectBankSessionResponse)
def connect_bank_session(
    business: Business = Depends(get_owned_business),
) -> ConnectBankSessionResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    settings = get_settings()
    return_url = settings.stripe_connect_return_url.replace(
        "{BUSINESS_ID}",
        str(business.id),
    )
    session = create_connect_bank_session(
        business.stripe_connect_account_id,
        country=business.country or "US",
        return_url=return_url,
    )
    return ConnectBankSessionResponse(
        client_secret=session["client_secret"],
        session_id=session["id"],
    )


@router.post("/bank-complete", response_model=ConnectRequirementsResponse)
def connect_bank_complete(
    body: ConnectBankCompleteRequest,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectRequirementsResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    complete_connect_bank(
        business.stripe_connect_account_id,
        body.financial_connections_account_id,
        country=business.country or "US",
    )
    req = _requirements_response(business, business.stripe_connect_account_id)
    business.connect_wizard_step = req.wizard_step
    db.commit()
    return req


@router.post("/accept-tos", response_model=ConnectRequirementsResponse)
def connect_accept_tos(
    body: ConnectAcceptTosRequest,
    request: Request,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectRequirementsResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    client_ip = body.ip or (request.client.host if request.client else None)
    accept_connect_tos(business.stripe_connect_account_id, ip=client_ip)
    req = _requirements_response(business, business.stripe_connect_account_id)
    business.connect_wizard_step = req.wizard_step
    db.commit()
    return req


@router.post("/submit", response_model=ConnectSubmitResponse)
def connect_submit(
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
) -> ConnectSubmitResponse:
    assert_business_verified(business)
    _assert_embedded_initialized(business)

    payload = submit_embedded_connect(business.stripe_connect_account_id)
    business.connect_onboarding_complete = payload.get("onboarding_complete", False)
    business.connect_wizard_step = 8 if business.connect_onboarding_complete else 7
    db.commit()

    return ConnectSubmitResponse(
        onboarding_complete=business.connect_onboarding_complete,
        charges_enabled=payload.get("charges_enabled", False),
        requirements_due=payload.get("requirements_due", []),
    )


@router.post("/hosted-fallback", response_model=ConnectHostedFallbackResponse)
def connect_hosted_fallback(
    business: Business = Depends(get_owned_business),
) -> ConnectHostedFallbackResponse:
    """Deprecated — embedded wizard is required."""
    assert_business_verified(business)
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Hosted Connect onboarding is disabled. Use the in-app Connect wizard.",
    )


@router.get("/dashboard-link", response_model=ConnectHostedFallbackResponse)
def connect_dashboard_link(
    business: Business = Depends(get_owned_business),
) -> ConnectHostedFallbackResponse:
    """Deprecated — manage payouts in-app."""
    assert_business_verified(business)
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Stripe Express dashboard is disabled. View Connect status in the app.",
    )
