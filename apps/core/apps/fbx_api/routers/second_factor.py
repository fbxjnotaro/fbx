from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from apps.fbx_api.deps import Authenticated, require_second_factor, require_session
from apps.fbx_api.schemas import (
    AcceptedResponse,
    RecoveryCodesResponse,
    SecondFactorCode,
    SecondFactorSecret,
    SecondFactorStatus,
)
from fbx_platform import second_factor
from fbx_platform.database import get_db

# Under /auth/, so the rate limit per IP address covers it.
router = APIRouter(prefix="/auth/second-factor", tags=["second-factor"])


@router.get("", response_model=SecondFactorStatus)
def get_status(
    current: Authenticated = Depends(require_session), db: Session = Depends(get_db)
) -> SecondFactorStatus:
    return SecondFactorStatus(
        enabled=second_factor.is_enabled(db, current.user),
        verified=second_factor.is_fresh(current.session),
        recovery_codes_left=second_factor.recovery_codes_left(db, current.user),
    )


@router.post("/setup", response_model=AcceptedResponse, status_code=status.HTTP_202_ACCEPTED)
def start_setup(
    current: Authenticated = Depends(require_session), db: Session = Depends(get_db)
) -> AcceptedResponse:
    second_factor.start_setup(db, current.session, current.user)
    return AcceptedResponse()


@router.post("/setup/email", response_model=SecondFactorSecret)
def confirm_email_code(
    body: SecondFactorCode,
    response: Response,
    current: Authenticated = Depends(require_session),
    db: Session = Depends(get_db),
) -> SecondFactorSecret:
    secret, qr_image = second_factor.confirm_email_code(
        db, current.session, current.user, body.code
    )
    response.headers["Cache-Control"] = "no-store"
    return SecondFactorSecret(secret=secret, qr_image=qr_image)


@router.post("/setup/app", response_model=RecoveryCodesResponse)
def confirm_app(
    body: SecondFactorCode,
    response: Response,
    current: Authenticated = Depends(require_session),
    db: Session = Depends(get_db),
) -> RecoveryCodesResponse:
    codes = second_factor.confirm_app(db, current.session, current.user, body.code)
    response.headers["Cache-Control"] = "no-store"
    return RecoveryCodesResponse(recovery_codes=codes)


@router.post("/verify", status_code=status.HTTP_204_NO_CONTENT)
def verify(
    body: SecondFactorCode,
    current: Authenticated = Depends(require_session),
    db: Session = Depends(get_db),
) -> None:
    second_factor.verify(db, current.session, current.user, body.code)


@router.post("/recovery-codes", response_model=RecoveryCodesResponse)
def new_recovery_codes(
    response: Response,
    current: Authenticated = Depends(require_second_factor),
    db: Session = Depends(get_db),
) -> RecoveryCodesResponse:
    codes = second_factor.new_recovery_codes(db, current.user)
    response.headers["Cache-Control"] = "no-store"
    return RecoveryCodesResponse(recovery_codes=codes)
