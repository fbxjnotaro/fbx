"""Confirm event attendance in Firestore after paid checkout (test-injected only)."""

from __future__ import annotations

import logging

from fbx_platform import firestore_events

logger = logging.getLogger(__name__)

_firestore_rsvp_log: list[tuple[str, str]] = []


def clear_test_rsvp_log() -> None:
    _firestore_rsvp_log.clear()


def get_test_rsvp_log() -> list[tuple[str, str]]:
    return list(_firestore_rsvp_log)


def confirm_event_attendance(*, event_id: str, buyer_id: str) -> bool:
    """Fails closed outside tests: Core no longer holds Firebase Admin credentials."""
    if firestore_events._firestore_test_events is None:
        logger.warning("Firestore unavailable; RSVP not confirmed for event %s", event_id)
        return False
    _firestore_rsvp_log.append((event_id, buyer_id))
    return True
