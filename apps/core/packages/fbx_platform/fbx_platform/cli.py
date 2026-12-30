"""Server-side commands. Run inside the Core container, e.g. `python -m fbx_platform.cli provision-ceo`."""

from __future__ import annotations

import argparse
import sys

from fbx_platform import second_factor
from fbx_platform.account_closure import erase_again
from fbx_platform.auth import get_user_by_email
from fbx_platform.config import get_settings
from fbx_platform.database import SessionLocal
from fbx_platform.event_expiry import archive_ended_published_events
from fbx_platform.plus_billing import create_test_prices
from fbx_platform.provision import ProvisionError, provision_ceo

MESSAGES = {
    "already_admin": "{email} is already an active Admin. Nothing changed.",
    "created": "Created Admin {email}.",
    "updated": "Promoted {email} to Admin and marked the account verified.",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m fbx_platform.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "provision-ceo",
        help="Create or promote the CEO as the single fbx Admin. Reads FBX_CEO_EMAIL.",
    )
    commands.add_parser(
        "archive-ended-events",
        help="Archive published events whose end is past. Same work as the Core schedule.",
    )
    commands.add_parser(
        "setup-plus-stripe",
        help="Create or reuse the fbx Plus product and prices in Stripe test mode, and print their ids.",
    )
    reset = commands.add_parser(
        "reset-second-factor",
        help="Remove the second factor of a user who lost the phone and the recovery codes. "
        "Check who is asking first.",
    )
    reset.add_argument("email")
    commands.add_parser(
        "erase-closed-accounts",
        help="Delete again the accounts a restored backup brought back. Reads one id per line from "
        "stdin. Used by deploy/backup.sh.",
    )
    args = parser.parse_args(argv)

    if args.command == "erase-closed-accounts":
        ids = [line.strip() for line in sys.stdin if line.strip()]
        with SessionLocal() as db:
            erased, by_hand = erase_again(db, ids)
        print(f"Contas apagadas outra vez: {erased}.")
        for user_id in by_hand:
            print(f"AVISO: apague à mão a conta {user_id}: outras pessoas dependem dela nesta cópia.")
        return 0

    if args.command == "reset-second-factor":
        with SessionLocal() as db:
            user = get_user_by_email(db, args.email)
            if user is None or not second_factor.reset(db, user):
                print("Error: no account with a second factor has this e-mail.", file=sys.stderr)
                return 1
        print(f"Removed the second factor of {_mask_email(args.email.strip().lower())}.")
        return 0

    if args.command == "archive-ended-events":
        with SessionLocal() as db:
            archived = archive_ended_published_events(db)
        print(f"Archived {archived} published events whose end is past.")
        return 0

    if args.command == "setup-plus-stripe":
        try:
            prices = create_test_prices()
        except ValueError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 2
        for interval, price in prices.items():
            print(f"STRIPE_PLUS_{interval.upper()}_PRICE_ID={price}")
        return 0

    if args.command == "provision-ceo":
        settings = get_settings()
        email = settings.ceo_email.strip()
        if not email:
            print(
                "FBX_CEO_EMAIL is not set. Put it in the private .env file, not in the repository.",
                file=sys.stderr,
            )
            return 2
        password = settings.ceo_password or None
        with SessionLocal() as db:
            try:
                outcome, generated = provision_ceo(db, email, password)
            except ProvisionError as error:
                print(f"Error: {error.code}: {error.detail}", file=sys.stderr)
                return 1
        print(MESSAGES[outcome].format(email=_mask_email(email.strip().lower())))
        if generated:
            print(f"Generated password (shown once): {generated}")
    return 0


def _mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    if not local or not domain:
        return "***"
    return f"{local[0]}***@{domain}"


if __name__ == "__main__":
    sys.exit(main())
