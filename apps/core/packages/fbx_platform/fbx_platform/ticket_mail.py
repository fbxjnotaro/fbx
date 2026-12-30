"""E-mails about a reserved place. The organizer sees only the name and the code, never the address."""

from __future__ import annotations

import logging
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from fbx_platform.event_expiry import as_utc
from fbx_platform.mailer import one_line, send_email, web
from fbx_platform.models import Event, Reservation, TicketMode, User
from fbx_platform.ticket_sales import seller_name

logger = logging.getLogger(__name__)

_SUBJECT = {
    "en": {
        "reserved": "Functional Box: your place at {event}",
        "paid": "Functional Box: payment confirmed for {event}",
        "canceled": "Functional Box: your place at {event} was canceled",
    },
    "de": {
        "reserved": "Functional Box: dein Platz bei {event}",
        "paid": "Functional Box: Zahlung bestätigt für {event}",
        "canceled": "Functional Box: dein Platz bei {event} wurde storniert",
    },
    "fr": {
        "reserved": "Functional Box : votre place pour {event}",
        "paid": "Functional Box : paiement confirmé pour {event}",
        "canceled": "Functional Box : votre place pour {event} a été annulée",
    },
    "it": {
        "reserved": "Functional Box: il tuo posto per {event}",
        "paid": "Functional Box: pagamento confermato per {event}",
        "canceled": "Functional Box: il tuo posto per {event} è stato annullato",
    },
    "es": {
        "reserved": "Functional Box: tu plaza en {event}",
        "paid": "Functional Box: pago confirmado para {event}",
        "canceled": "Functional Box: tu plaza en {event} se ha cancelado",
    },
}
_NEXT = {
    "en": {
        "twint": "Your place is reserved. Pay {amount} by TWINT to complete it.",
        "on_site": "Your place is reserved. You pay {amount} at the event.",
        "free": "Your place is reserved.",
        "paid": "The organizer confirmed your payment of {amount}.",
        "canceled": "The organizer canceled your place. If you have already paid, ask the organizer for a refund. The payment did not go through fbx.",
    },
    "de": {
        "twint": "Dein Platz ist reserviert. Bezahle {amount} mit TWINT, um die Buchung abzuschliessen.",
        "on_site": "Dein Platz ist reserviert. Du bezahlst {amount} vor Ort.",
        "free": "Dein Platz ist reserviert.",
        "paid": "Der Veranstalter hat deine Zahlung von {amount} bestätigt.",
        "canceled": "Der Veranstalter hat deinen Platz storniert. Falls du schon bezahlt hast, verlange das Geld beim Veranstalter zurück. Die Zahlung lief nicht über fbx.",
    },
    "fr": {
        "twint": "Votre place est réservée. Payez {amount} avec TWINT pour terminer.",
        "on_site": "Votre place est réservée. Vous payez {amount} sur place.",
        "free": "Votre place est réservée.",
        "paid": "L’organisateur a confirmé votre paiement de {amount}.",
        "canceled": "L’organisateur a annulé votre place. Si vous avez déjà payé, demandez le remboursement à l’organisateur. Le paiement n’est pas passé par fbx.",
    },
    "it": {
        "twint": "Il tuo posto è riservato. Paga {amount} con TWINT per completare.",
        "on_site": "Il tuo posto è riservato. Paghi {amount} sul posto.",
        "free": "Il tuo posto è riservato.",
        "paid": "L’organizzatore ha confermato il tuo pagamento di {amount}.",
        "canceled": "L’organizzatore ha annullato il tuo posto. Se hai già pagato, chiedi il rimborso all’organizzatore. Il pagamento non è passato da fbx.",
    },
    "es": {
        "twint": "Tu plaza está reservada. Paga {amount} con TWINT para completarla.",
        "on_site": "Tu plaza está reservada. Pagas {amount} en el evento.",
        "free": "Tu plaza está reservada.",
        "paid": "El organizador ha confirmado tu pago de {amount}.",
        "canceled": "El organizador ha cancelado tu plaza. Si ya has pagado, pide el reembolso al organizador. El pago no pasó por fbx.",
    },
}
_LINES = {
    "en": "Organizer: {seller}\nCode: {code}\n\nYour place: {link}",
    "de": "Veranstalter: {seller}\nCode: {code}\n\nDein Platz: {link}",
    "fr": "Organisateur : {seller}\nCode : {code}\n\nVotre place : {link}",
    "it": "Organizzatore: {seller}\nCodice: {code}\n\nIl tuo posto: {link}",
    "es": "Organizador: {seller}\nCódigo: {code}\n\nTu plaza: {link}",
}


def send_reservation_mail(
    db: Session, reservation: Reservation, kind: Literal["reserved", "paid", "canceled"]
) -> None:
    """The place is already saved and on the site, so a failed e-mail does not fail the request."""
    user = db.get(User, reservation.user_id)
    event = db.get(Event, reservation.event_id)
    if user is None or not user.email or event is None:
        return
    locale = reservation.locale if reservation.locale in _SUBJECT else "en"
    amount = f"{reservation.currency} {(reservation.amount_cents or 0) / 100:.2f}"
    text = kind
    if kind != "canceled" and not reservation.amount_cents:
        text = "free"
    elif kind == "reserved":
        text = "twint" if reservation.mode == TicketMode.twint else "on_site"
    when = as_utc(event.starts_at).astimezone(ZoneInfo(event.timezone)).strftime("%Y-%m-%d %H:%M")
    place = f"{one_line(event.location)}\n" if event.location else ""
    body = "\n".join(
        [
            _NEXT[locale][text].format(amount=amount),
            "",
            one_line(event.name),
            when,
            place
            + _LINES[locale].format(
                seller=one_line(seller_name(db, event)) or "fbx",
                code=reservation.code,
                link=web(f"tickets/{event.id}"),
            ),
        ]
    )
    try:
        send_email(
            user.email, _SUBJECT[locale][kind].format(event=one_line(event.name)), body, locale
        )
    except Exception:
        logger.exception("Could not send the %s e-mail of reservation %s", kind, reservation.id)
