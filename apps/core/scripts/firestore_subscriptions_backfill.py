#!/usr/bin/env python3
"""
One-time backfill: Firestore businesses + user status → Core Postgres.

Requires:
  - firebase-admin (not a Core dependency; pulled in per run with `uv run --with`)
  - GOOGLE_APPLICATION_CREDENTIALS
  - DATABASE_URL

Usage:
  cd apps/core
  uv run --with firebase-admin python scripts/firestore_subscriptions_backfill.py --dry-run
  uv run --with firebase-admin python scripts/firestore_subscriptions_backfill.py

Maps:
  users.status Partner → users.role partner
  businesses collection → businesses + business_subscriptions (manual verify)
  users.myBusinessId → additional business rows if found in Firestore by id

This script does NOT write to Firestore. After backfill, set DATA_BACKEND=core in Flutter.
"""

from __future__ import annotations

import argparse
import os
import sys
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "packages", "fbx_platform"))

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from fbx_platform.models import (
    Business,
    BusinessSubscription,
    SubscriptionStatus,
    User,
    UserRole,
)


def _init_firestore():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if not cred_path or not os.path.isfile(cred_path):
            raise SystemExit("Set GOOGLE_APPLICATION_CREDENTIALS to service account JSON")
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    return firestore.client()


def backfill(dry_run: bool) -> None:
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise SystemExit("Set DATABASE_URL")

    fs = _init_firestore()
    engine = create_engine(db_url)

    with Session(engine) as db:
        users_snap = fs.collection("users").stream()
        for doc in users_snap:
            data = doc.to_dict() or {}
            uid = doc.id
            status = str(data.get("status", "Common"))
            user = db.get(User, uid)
            if user is None:
                print(f"skip unknown user {uid} (not in Postgres yet — login via Core first)")
                continue
            if status.lower().startswith("p") and user.role != UserRole.partner:
                print(f"promote {uid} → partner")
                if not dry_run:
                    user.role = UserRole.partner

        biz_snap = fs.collection("businesses").stream()
        for doc in biz_snap:
            data = doc.to_dict() or {}
            owner_id = data.get("ownerId") or data.get("owner_id")
            if not owner_id:
                continue
            email = data.get("email") or f"{doc.id}@import.local"
            existing = db.scalar(select(Business).where(Business.email == email))
            if existing:
                print(f"skip business email {email}")
                continue
            print(f"import business {data.get('title')} owner={owner_id}")
            if dry_run:
                continue
            business = Business(
                id=uuid.UUID(doc.id) if _is_uuid(doc.id) else uuid.uuid4(),
                owner_id=owner_id,
                title=data.get("title") or "Imported",
                description=data.get("description") or "",
                email=email,
                bank_name=data.get("bankName"),
                swift_code=data.get("swiftCode"),
                iban=data.get("iBAN"),
                is_verified=bool(data.get("isVerifed") or data.get("is_verified")),
            )
            db.add(business)
            db.flush()
            db.add(
                BusinessSubscription(
                    business_id=business.id,
                    status=SubscriptionStatus.active if business.is_verified else SubscriptionStatus.incomplete,
                )
            )

        if not dry_run:
            db.commit()
    print("done")


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    backfill(dry_run=args.dry_run)
