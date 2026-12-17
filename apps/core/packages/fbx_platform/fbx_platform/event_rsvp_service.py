"""Confirm event attendance in Firestore after paid checkout."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

_firestore_rsvp_log: list[tuple[str, str]] = []


def clear_test_rsvp_log() -> None:
    _firestore_rsvp_log.clear()


def get_test_rsvp_log() -> list[tuple[str, str]]:
    return list(_firestore_rsvp_log)


def confirm_event_attendance(*, event_id: str, buyer_id: str) -> bool:
    """Add buyer to event confirmMembers and user's confirmedEvents."""
    if _firestore_test_events_mode():
        _firestore_rsvp_log.append((event_id, buyer_id))
        return True

    try:
        from fbx_platform.auth import _init_firebase
        from firebase_admin import firestore
    except ImportError:
        logger.warning("Firebase unavailable — cannot confirm RSVP for %s", event_id)
        return False

    try:
        _init_firebase()
        db = firestore.client()
        event_ref = db.collection("events").document(event_id)
        user_ref = db.collection("users").document(buyer_id)

        event_ref.update(
            {
                "confirmMembers": firestore.ArrayUnion([buyer_id]),
                "invitedMembers": firestore.ArrayRemove([buyer_id]),
            }
        )
        user_ref.update(
            {
                "confirmedEvents": firestore.ArrayUnion([event_id]),
                "invitedEvents": firestore.ArrayRemove([event_id]),
            }
        )
        return True
    except Exception:
        logger.exception("Firestore RSVP failed for event %s buyer %s", event_id, buyer_id)
        return False


def _firestore_test_events_mode() -> bool:
    from fbx_platform.firestore_events import _firestore_test_events

    return _firestore_test_events is not None
