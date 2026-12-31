"""Tells the Admins that a photo link or a report waits for them. Internal, so only in English."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from fbx_platform.event_media import looks_private
from fbx_platform.mailer import one_line, send_email, web
from fbx_platform.models import Event, ReportReason, User, UserRole, UserStatus

logger = logging.getLogger(__name__)

_REASONS = {
    ReportReason.sexual: "sexual content",
    ReportReason.sexist: "sexist content",
    ReportReason.wrong: "wrong information",
    ReportReason.other: "something else",
}


def admin_addresses(db: Session) -> list[str]:
    return list(
        db.scalars(
            select(User.email).where(
                User.role == UserRole.admin,
                User.status == UserStatus.active,
                User.email.is_not(None),
            )
        )
    )


def new_links_email(event: Event, urls: Sequence[str]) -> tuple[str, str]:
    lines = [
        f"{url}\nThis may be from a private account. Then nobody sees it." if looks_private(url) else url
        for url in urls
    ]
    return (
        f"Functional Box: photo to check for {one_line(event.name)}",
        "A provider added a photo link. Visitors do not see it until you approve it.\n\n"
        f"Event: {one_line(event.name)}\n\n" + "\n\n".join(lines) + f"\n\nLook and decide: {_page()}",
    )


def report_email(event: Event, reason: ReportReason) -> tuple[str, str]:
    """Without the text of the report: it is deleted once settled, an e-mail is not."""
    return (
        f"Functional Box: report about {one_line(event.name)}",
        f"Someone reported an event page.\n\nEvent: {one_line(event.name)}\n"
        f"Reason: {_REASONS[reason]}\n\nLook and decide: {_page()}",
    )


def send_to_admins(addresses: Sequence[str], subject: str, body: str) -> None:
    """Runs after the answer. Everything is in the admin area too, so a failure is only logged."""
    for address in addresses:
        try:
            send_email(address, subject, body)
        except Exception:
            logger.exception("Could not send a moderation e-mail")


def _page() -> str:
    return web("adminx7ua/fotos")
