"""Platform fee calculation for Connect event ticket charges."""

from __future__ import annotations

from dataclasses import dataclass

from fbx_platform.config import get_settings
from fbx_platform.models import EventFeeDisplayMode, UserRole


@dataclass(frozen=True)
class EventTicketQuote:
    list_price_cents: int
    fee_cents: int
    customer_total_cents: int
    partner_net_cents: int
    fee_percent: float
    display_mode: str

    @property
    def list_price_dollars(self) -> float:
        return self.list_price_cents / 100.0

    @property
    def customer_total_dollars(self) -> float:
        return self.customer_total_cents / 100.0

    @property
    def partner_net_dollars(self) -> float:
        return self.partner_net_cents / 100.0


def get_platform_fee_percent(role: UserRole) -> float:
    settings = get_settings()
    if role == UserRole.partner:
        return settings.stripe_partner_event_fee_percent
    return settings.stripe_connect_application_fee_percent


def compute_fee_cents(list_price_cents: int, fee_percent: float) -> int:
    return int(round(list_price_cents * fee_percent / 100.0))


def quote_event_ticket(
    *,
    list_price_cents: int,
    fee_percent: float,
    display_mode: str,
) -> EventTicketQuote:
    fee_cents = compute_fee_cents(list_price_cents, fee_percent)
    mode = display_mode or EventFeeDisplayMode.included.value

    if mode == EventFeeDisplayMode.on_top.value:
        customer_total_cents = list_price_cents + fee_cents
        partner_net_cents = list_price_cents
    else:
        customer_total_cents = list_price_cents
        partner_net_cents = list_price_cents - fee_cents

    return EventTicketQuote(
        list_price_cents=list_price_cents,
        fee_cents=fee_cents,
        customer_total_cents=customer_total_cents,
        partner_net_cents=max(partner_net_cents, 0),
        fee_percent=fee_percent,
        display_mode=mode,
    )
