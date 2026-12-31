from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import Response as RawResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from stripe import StripeClient

from apps.fbx_api.deps import get_current_user
from fbx_platform import reservations, ticket_orders
from fbx_platform.connect_sellers import ticket_client
from fbx_platform.database import get_db
from fbx_platform.models import Event, User, UserRole
from fbx_platform.ticket_overview import overview
from fbx_platform.ticket_sales import options, sales_open

router = APIRouter(tags=["tickets"])


def _require_open() -> None:
    if not sales_open():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="sales_unavailable")


@router.get("/ticket-options")
def get_ticket_options(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """The ways to sell that this person can choose on the event form."""
    return options(db, user)


class OrderRequest(BaseModel):
    amount_cents: int = Field(gt=0)
    locale: str = Field(min_length=2, max_length=8)


@router.get("/events/{event_id}/ticket", dependencies=[Depends(_require_open)])
def get_ticket(
    event_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return ticket_orders.ticket_page(db, user, event_id)


@router.post("/events/{event_id}/orders")
def create_order(
    event_id: UUID,
    body: OrderRequest,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    client: StripeClient = Depends(ticket_client),
) -> dict:
    started = ticket_orders.start_order(db, client, user, event_id, body.amount_cents, body.locale)
    response.headers["Cache-Control"] = "no-store"
    return started


class ReservationRequest(BaseModel):
    # The price the visitor saw. Null when the organizer gave none.
    amount_cents: int | None = Field(ge=0)
    locale: str = Field(min_length=2, max_length=8)


@router.post("/events/{event_id}/reservations", dependencies=[Depends(_require_open)])
def create_reservation(
    event_id: UUID,
    body: ReservationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return reservations.reserve(db, user, event_id, body.amount_cents, body.locale)


# Not behind `_require_open`: whoever holds a place must be able to settle it at any time.
@router.post("/reservations/{reservation_id}/paid", status_code=status.HTTP_204_NO_CONTENT)
def confirm_reservation(
    reservation_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    reservations.confirm_paid(db, user, reservation_id)


@router.post("/reservations/{reservation_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel_reservation(
    reservation_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    reservations.cancel(db, user, reservation_id)


@router.get("/events/{event_id}/sales")
def get_sales(
    event_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Only for the organizer and the Admin."""
    event = db.get(Event, event_id)
    if event is None or (event.owner_id != user.id and user.role != UserRole.admin):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Event not found")
    return overview(db, event)


@router.get("/orders/{order_id}")
def get_order(
    order_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return ticket_orders.read_order(db, user, order_id)


@router.get("/orders/{order_id}/invoice.pdf")
def get_invoice(
    order_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RawResponse:
    pdf = ticket_orders.invoice_pdf(db, user, order_id)
    return RawResponse(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="invoice-{order_id}.pdf"',
            "Cache-Control": "no-store",
        },
    )
