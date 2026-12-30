from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from apps.fbx_api.deps import Authenticated, require_session
from apps.fbx_api.schemas import (
    AcceptedResponse,
    AccountClosureConfirm,
    AccountClosureStart,
    AccountClosureStatus,
)
from fbx_platform import account_closure, auth
from fbx_platform.database import get_db

# Under /auth/, so the rate limit per IP address covers it. No route takes an account id:
# the account is always the one of the session cookie.
router = APIRouter(prefix="/auth/account-closure", tags=["account-closure"])


@router.get("", response_model=AccountClosureStatus)
def get_status(
    current: Authenticated = Depends(require_session), db: Session = Depends(get_db)
) -> AccountClosureStatus:
    return AccountClosureStatus(**account_closure.preview(db, current.user)._asdict())


@router.post("", response_model=AcceptedResponse, status_code=status.HTTP_202_ACCEPTED)
def start(
    body: AccountClosureStart,
    current: Authenticated = Depends(require_session),
    db: Session = Depends(get_db),
) -> AcceptedResponse:
    account_closure.start(db, current.user, body.locale)
    return AcceptedResponse()


@router.post("/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm(
    body: AccountClosureConfirm,
    response: Response,
    current: Authenticated = Depends(require_session),
    db: Session = Depends(get_db),
) -> None:
    account_closure.confirm(db, current.user, body.code, body.locale)
    auth.clear_session_cookie(response)
