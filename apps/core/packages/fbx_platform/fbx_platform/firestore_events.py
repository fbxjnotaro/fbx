"""Read Firestore event documents for server-side payment validation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

_firestore_test_events: dict[str, dict[str, Any]] | None = None


def set_test_events(events: dict[str, dict[str, Any]] | None) -> None:
    """Test hook — inject events without Firebase."""
    global _firestore_test_events
    _firestore_test_events = events


@dataclass(frozen=True)
class FirestoreEvent:
    event_id: str
    owner_id: str
    business_id: str | None
    price: float
    member_limit: int
    confirm_members: list[str]
    starts_at: datetime | None
    is_public: bool
    name: str

    @property
    def list_price_cents(self) -> int:
        return int(round(self.price * 100))

    @property
    def is_paid(self) -> bool:
        return self.price > 0

    def is_full(self) -> bool:
        if self.member_limit <= 0:
            return False
        return len(self.confirm_members) >= self.member_limit

    def is_past(self) -> bool:
        if self.starts_at is None:
            return False
        now = datetime.now(timezone.utc)
        start = self.starts_at
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        return start < now


def _parse_timestamp(value: Any) -> datetime | None:
    if value is None:
        return None
    if hasattr(value, "timestamp"):
        return datetime.fromtimestamp(value.timestamp(), tz=timezone.utc)
    if isinstance(value, datetime):
        return value
    return None


def _doc_to_event(event_id: str, data: dict[str, Any]) -> FirestoreEvent:
    confirm_raw = data.get("confirmMembers") or []
    confirm_members = [str(m) for m in confirm_raw] if isinstance(confirm_raw, list) else []

    price_raw = data.get("price", 0)
    try:
        price = float(price_raw)
    except (TypeError, ValueError):
        price = 0.0

    limit_raw = data.get("memberLimt", data.get("member_limit", 0))
    try:
        member_limit = int(limit_raw)
    except (TypeError, ValueError):
        member_limit = 0

    business_id = data.get("businessId") or data.get("business_id")
    if business_id is not None:
        business_id = str(business_id)

    return FirestoreEvent(
        event_id=event_id,
        owner_id=str(data.get("ownerId") or ""),
        business_id=business_id,
        price=price,
        member_limit=member_limit,
        confirm_members=confirm_members,
        starts_at=_parse_timestamp(data.get("from")),
        is_public=bool(data.get("isPublic", True)),
        name=str(data.get("name") or "Event"),
    )


def get_firestore_event(event_id: str) -> FirestoreEvent | None:
    if _firestore_test_events is not None:
        raw = _firestore_test_events.get(event_id)
        if raw is None:
            return None
        return _doc_to_event(event_id, raw)

    try:
        from fbx_platform.auth import _init_firebase
        from firebase_admin import firestore
    except ImportError:
        return None

    try:
        _init_firebase()
        doc = firestore.client().collection("events").document(event_id).get()
        if not doc.exists:
            return None
        data = doc.to_dict() or {}
        return _doc_to_event(event_id, data)
    except Exception:
        return None
