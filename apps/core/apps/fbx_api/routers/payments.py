import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from apps.fbx_api.deps import get_current_user, get_owned_business
from apps.fbx_api.schemas import FeeSummaryResponse
from fbx_platform.database import get_db
from fbx_platform.fee_service import quote_sample_ticket
from fbx_platform.models import Business, User

router = APIRouter(prefix="/payments", tags=["payments"])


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
