"""Second factor for the seller area: an authenticator app (TOTP, RFC 6238) plus recovery codes.

Signing in does not change. A session that gave a code recently may open seller accounts.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import secrets
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

import segno
from cryptography.fernet import Fernet
from fastapi import HTTPException, status
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from fbx_platform.auth import revoke_user_sessions, utcnow
from fbx_platform.config import get_settings
from fbx_platform.mailer import send_email
from fbx_platform.models import (
    RecoveryCode,
    SecondFactor,
    SecondFactorSetup,
    User,
    UserSession,
)
from fbx_platform.rate_limit import check_rate_limit
from fbx_platform.security import hash_token

logger = logging.getLogger(__name__)

ISSUER = "Functional Box"
STEP_SECONDS = 30
SETUP_MINUTES = 15
EMAILS_PER_HOUR = 5
MAX_FAILED_ATTEMPTS = 5
LOCK_MINUTES = 15
RECOVERY_CODES = 10
# No 0, 1, I, L, O or U: the codes are copied by hand.
_RECOVERY_ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"


def is_fresh(session: UserSession) -> bool:
    if session.second_factor_at is None:
        return False
    valid = timedelta(minutes=get_settings().second_factor_valid_minutes)
    return _aware(session.second_factor_at) > utcnow() - valid


def is_enabled(db: Session, user: User) -> bool:
    return db.get(SecondFactor, user.id) is not None


def recovery_codes_left(db: Session, user: User) -> int:
    return db.scalar(
        select(func.count())
        .select_from(RecoveryCode)
        .where(RecoveryCode.user_id == user.id, RecoveryCode.used_at.is_(None))
    )


def start_setup(db: Session, session: UserSession, user: User) -> None:
    """E-mails a code first, so a stolen password alone cannot set up the thief's own phone."""
    _cipher()
    if user.email is None or user.email_verified_at is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="email_not_verified")
    _lock(db, user)
    _assert_may_change(db, session, user)
    if not check_rate_limit(f"second-factor-email:{user.id}", EMAILS_PER_HOUR, 3600):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="too_many_emails")
    code = f"{secrets.randbelow(10**6):06d}"
    db.merge(
        SecondFactorSetup(
            user_id=user.id,
            email_code_hash=_email_code_hash(user, code),
            secret_encrypted=None,
            failed_attempts=0,
            expires_at=utcnow() + timedelta(minutes=SETUP_MINUTES),
        )
    )
    db.commit()
    send_email(
        user.email,
        "Functional Box: your confirmation code",
        f"Your code to set up two-step verification: {code}\n\n"
        f"It expires in {SETUP_MINUTES} minutes. Never share it. "
        "If you did not ask for it, someone knows your password: change it now.",
    )


def confirm_email_code(db: Session, session: UserSession, user: User, code: str) -> tuple[str, str]:
    """Returns the new secret and its QR code, both shown once."""
    cipher = _cipher()
    _lock(db, user)
    _assert_may_change(db, session, user)
    setup = _open_setup(db, user)
    if setup.email_code_hash is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="setup_expired")
    if not hmac.compare_digest(setup.email_code_hash, _email_code_hash(user, _clean(code))):
        setup.failed_attempts += 1
        if setup.failed_attempts >= MAX_FAILED_ATTEMPTS:
            db.delete(setup)
        db.commit()
        raise _invalid_code()
    secret = base64.b32encode(secrets.token_bytes(20)).decode()
    setup.email_code_hash = None
    setup.secret_encrypted = cipher.encrypt(secret.encode()).decode()
    db.commit()
    return secret, segno.make(_otpauth_uri(user, secret)).svg_data_uri(scale=5, border=4)


def confirm_app(db: Session, session: UserSession, user: User, code: str) -> list[str]:
    """The first code of the new app puts it in use and returns fresh recovery codes."""
    cipher = _cipher()
    _lock(db, user)
    _assert_may_change(db, session, user)
    setup = _open_setup(db, user)
    if setup.secret_encrypted is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="setup_expired")
    step = _matching_step(cipher.decrypt(setup.secret_encrypted.encode()).decode(), _clean(code))
    if step is None:
        raise _invalid_code()
    db.merge(
        SecondFactor(
            user_id=user.id,
            secret_encrypted=setup.secret_encrypted,
            last_step=step,
            failed_attempts=0,
            locked_until=None,
        )
    )
    db.delete(setup)
    codes = _replace_recovery_codes(db, user)
    # Other browsers have to show the new app.
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.id != session.id)
        .values(second_factor_at=None)
        .execution_options(synchronize_session=False)
    )
    session.second_factor_at = utcnow()
    db.commit()
    _notify(user, "Two-step verification with an authenticator app was set up for your account.")
    return codes


def verify(db: Session, session: UserSession, user: User, code: str) -> None:
    """Accepts a code of the app or a recovery code, each only once."""
    cipher = _cipher()
    _lock(db, user)
    factor = db.get(SecondFactor, user.id, populate_existing=True)
    if factor is None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="second_factor_not_set_up")
    now = utcnow()
    if factor.locked_until is not None and _aware(factor.locked_until) > now:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="second_factor_locked")
    code = _clean(code)
    step = _matching_step(cipher.decrypt(factor.secret_encrypted.encode()).decode(), code)
    used_recovery_code = False
    if step is not None and step > factor.last_step:
        factor.last_step = step
    elif _use_recovery_code(db, user, code):
        used_recovery_code = True
    else:
        # Only a right code resets the count, so after the first lock each wrong one locks again.
        factor.failed_attempts += 1
        if factor.failed_attempts >= MAX_FAILED_ATTEMPTS:
            factor.locked_until = now + timedelta(minutes=LOCK_MINUTES)
        db.commit()
        raise _invalid_code()
    factor.failed_attempts = 0
    factor.locked_until = None
    session.second_factor_at = now
    db.commit()
    if used_recovery_code:
        left = recovery_codes_left(db, user)
        _notify(user, f"A recovery code was used to open your seller area. Codes left: {left}.")


def new_recovery_codes(db: Session, user: User) -> list[str]:
    _lock(db, user)
    if not is_enabled(db, user):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="second_factor_not_set_up")
    codes = _replace_recovery_codes(db, user)
    db.commit()
    _notify(user, "New recovery codes were created for your account. The old ones no longer work.")
    return codes


def reset(db: Session, user: User) -> bool:
    """For someone who lost the phone and the codes. Only the command line calls this."""
    _lock(db, user)
    if not is_enabled(db, user):
        return False
    for table in (RecoveryCode, SecondFactorSetup, SecondFactor):
        db.execute(delete(table).where(table.user_id == user.id))
    revoke_user_sessions(db, user.id)
    db.commit()
    _notify(user, "Two-step verification was removed from your account at your request.")
    return True


def totp(secret: str, step: int) -> str:
    digest = hmac.digest(base64.b32decode(secret), step.to_bytes(8, "big"), hashlib.sha1)
    offset = digest[-1] & 0x0F
    number = int.from_bytes(digest[offset : offset + 4], "big") & 0x7FFFFFFF
    return f"{number % 10**6:06d}"


def _matching_step(secret: str, code: str) -> int | None:
    """One step of tolerance each way, for slow typing and clocks that are a little off."""
    now = int(time.time()) // STEP_SECONDS
    for step in (now + 1, now, now - 1):
        if hmac.compare_digest(totp(secret, step).encode(), code.encode()):
            return step
    return None


def _cipher() -> Fernet:
    try:
        return Fernet(get_settings().second_factor_key)
    except ValueError:
        logger.error("SECOND_FACTOR_KEY is missing or is not a Fernet key")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail="second_factor_unavailable"
        ) from None


def _lock(db: Session, user: User) -> None:
    """One change at a time per user, so parallel guesses cannot share an attempt or a code."""
    db.get(User, user.id, with_for_update=True, populate_existing=True)


def _assert_may_change(db: Session, session: UserSession, user: User) -> None:
    if is_enabled(db, user) and not is_fresh(session):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="second_factor_required")


def _open_setup(db: Session, user: User) -> SecondFactorSetup:
    setup = db.get(SecondFactorSetup, user.id, populate_existing=True)
    if setup is None or _aware(setup.expires_at) <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="setup_expired")
    return setup


def _replace_recovery_codes(db: Session, user: User) -> list[str]:
    db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user.id))
    codes = [
        "-".join("".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(4)) for _ in range(3))
        for _ in range(RECOVERY_CODES)
    ]
    db.add_all(RecoveryCode(user_id=user.id, code_hash=hash_token(_clean(code))) for code in codes)
    return codes


def _use_recovery_code(db: Session, user: User, code: str) -> bool:
    row = db.scalar(
        select(RecoveryCode).where(
            RecoveryCode.code_hash == hash_token(code),
            RecoveryCode.user_id == user.id,
            RecoveryCode.used_at.is_(None),
        )
    )
    if row is None:
        return False
    row.used_at = utcnow()
    return True


def _notify(user: User, text: str) -> None:
    """The change is already saved, so a failing mail service must not turn it into an error."""
    try:
        send_email(
            user.email,
            "Functional Box: your account security changed",
            f"{text}\n\nIf this was not you, change your password and write to us at once.",
        )
    except Exception:
        logger.exception("Could not send a security notice")


def _otpauth_uri(user: User, secret: str) -> str:
    label = urllib.parse.quote(f"{ISSUER}:{user.email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={urllib.parse.quote(ISSUER)}"


def _email_code_hash(user: User, code: str) -> str:
    return hash_token(f"{user.id}:{code}")


def _clean(code: str) -> str:
    return "".join(code.split()).replace("-", "").upper()


def _invalid_code() -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, detail="code_invalid")


def _aware(value: datetime) -> datetime:
    """SQLite, used by the tests, gives times back without their zone."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
