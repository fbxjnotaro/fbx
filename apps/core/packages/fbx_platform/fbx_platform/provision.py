"""Create or promote the single fbx Admin (the CEO) so cookie login works."""

from __future__ import annotations

import secrets

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform.auth import get_user_by_email, utcnow
from fbx_platform.models import User, UserProfile, UserRole, UserStatus
from fbx_platform.security import hash_password, normalize_email


class ProvisionError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail
        super().__init__(detail)


def provision_ceo(
    db: Session, email: str, password: str | None = None
) -> tuple[str, str | None]:
    """Returns (outcome, generated_password). generated_password is set only when this call created it."""
    try:
        email = normalize_email(email)
    except HTTPException as error:
        raise ProvisionError("invalid_email", "FBX_CEO_EMAIL is not a valid e-mail address.") from error

    other_admin = db.scalar(
        select(User.id).where(User.role == UserRole.admin, User.email != email)
    )
    if other_admin is not None:
        raise ProvisionError(
            "admin_exists",
            "fbx already has an Admin. provision-ceo creates only the CEO.",
        )

    user = get_user_by_email(db, email)
    generated: str | None = None

    if user is None:
        secret, generated = _new_password(password)
        user = User(
            email=email,
            password_hash=_password_hash(secret),
            email_verified_at=utcnow(),
            status=UserStatus.active,
            role=UserRole.admin,
        )
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id, interests=[], capabilities={}))
        db.commit()
        return "created", generated

    already = (
        user.role == UserRole.admin
        and user.status == UserStatus.active
        and user.email_verified_at is not None
        and user.password_hash is not None
    )
    if already:
        return "already_admin", None

    if user.password_hash is None:
        secret, generated = _new_password(password)
        user.password_hash = _password_hash(secret)
    user.role = UserRole.admin
    user.status = UserStatus.active
    if user.email_verified_at is None:
        user.email_verified_at = utcnow()
    if user.profile is None:
        db.add(UserProfile(user_id=user.id, interests=[], capabilities={}))
    db.commit()
    return "updated", generated


def _new_password(password: str | None) -> tuple[str, str | None]:
    if password:
        return password, None
    generated = secrets.token_urlsafe(16)
    return generated, generated


def _password_hash(password: str) -> str:
    try:
        return hash_password(password)
    except HTTPException as error:
        raise ProvisionError(
            "password_too_weak",
            "FBX_CEO_PASSWORD must be 12 to 256 characters.",
        ) from error
