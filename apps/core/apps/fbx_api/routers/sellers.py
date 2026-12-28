from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from stripe import StripeClient

from apps.fbx_api.deps import get_current_user, get_owned_business, require_second_factor
from apps.fbx_api.schemas import (
    SellerAccount,
    SellerBusiness,
    SellerMeResponse,
    SellerSessionResponse,
    SellerStartRequest,
    SellerTax,
    SellerTaxRequest,
)
from fbx_platform import connect_sellers
from fbx_platform.config import get_settings
from fbx_platform.database import get_db
from fbx_platform.models import Business, ConnectSeller, User

router = APIRouter(
    prefix="/sellers", tags=["sellers"], dependencies=[Depends(connect_sellers.connect_client)]
)


def _tax(business: Business) -> SellerTax:
    return SellerTax(
        legal_name=business.legal_name,
        street=business.street,
        postal_code=business.postal_code,
        city=business.city,
        uid=business.uid,
        vat_rate_bps=business.vat_rate_bps,
    )


def _business(business: Business) -> SellerBusiness:
    return SellerBusiness(
        id=business.id, title=business.title, entity_type=business.entity_type, tax=_tax(business)
    )


def _me(db: Session, user: User) -> SellerMeResponse:
    business = connect_sellers.selling_business(db, user.id)
    seller = db.get(ConnectSeller, business.id) if business else None
    return SellerMeResponse(
        publishable_key=get_settings().stripe_publishable_key,
        business=_business(business) if business else None,
        account=SellerAccount.model_validate(seller) if seller else None,
    )


@router.get("/me", response_model=SellerMeResponse)
def get_my_seller(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SellerMeResponse:
    return _me(db, user)


@router.post(
    "", response_model=SellerMeResponse, dependencies=[Depends(require_second_factor)]
)
def start_selling(
    body: SellerStartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    client: StripeClient = Depends(connect_sellers.connect_client),
) -> SellerMeResponse:
    connect_sellers.start_selling(db, client, user, body.title, body.entity_type)
    return _me(db, user)


@router.put(
    "/{business_id}/tax-details",
    response_model=SellerMeResponse,
    dependencies=[Depends(require_second_factor)],
)
def save_tax_details(
    body: SellerTaxRequest,
    business: Business = Depends(get_owned_business),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SellerMeResponse:
    connect_sellers.save_tax_details(
        db,
        business,
        legal_name=body.legal_name,
        street=body.street,
        postal_code=body.postal_code,
        city=body.city,
        uid=body.uid,
        vat_rate_bps=body.vat_rate_bps,
    )
    return _me(db, user)


@router.post(
    "/{business_id}/account-session",
    response_model=SellerSessionResponse,
    dependencies=[Depends(require_second_factor)],
)
def create_account_session(
    response: Response,
    business: Business = Depends(get_owned_business),
    db: Session = Depends(get_db),
    client: StripeClient = Depends(connect_sellers.connect_client),
) -> SellerSessionResponse:
    seller = db.get(ConnectSeller, business.id)
    if seller is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no_seller")
    response.headers["Cache-Control"] = "no-store"
    return SellerSessionResponse(
        client_secret=connect_sellers.create_account_session(client, seller)
    )
