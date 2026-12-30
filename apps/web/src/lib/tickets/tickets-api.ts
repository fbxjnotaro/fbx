import { coreRequest } from "@/lib/core-api";
import { parseTimeZone } from "@/lib/map-home/events-api";
import { formatDateRange } from "@/lib/map-home/format";

export const TICKET_MODES = ["fbx", "twint", "on_site", "external"] as const;
/** By card on fbx, by TWINT to the organizer, at the event, or in the organizer's own shop. */
export type TicketMode = (typeof TICKET_MODES)[number];

export type TicketOptions = {
  /** False where Stripe is live: ticket sales are not launched yet. */
  open: boolean;
  card: "unavailable" | "no_account" | "pending" | "ready";
};

export function fetchTicketOptions(): Promise<TicketOptions> {
  return coreRequest("/v1/ticket-options");
}

export type HeldPlace = {
  id: string;
  code: string;
  mode: TicketMode;
  status: "reserved" | "paid";
  amount_cents: number | null;
  currency: string;
  /** The organizer's TWINT link with the amount and the code, while there is something to pay. */
  pay_url: string | null;
};

export type TicketPage = {
  event: {
    id: string;
    name: string;
    starts_at: string;
    ends_at: string;
    is_all_day: boolean;
    timezone: string;
    location: string;
  };
  mode: TicketMode | null;
  /** All the visitor pays. Null when the event has no known price. */
  price_cents: number | null;
  currency: string;
  seller_name: string;
  vat_rate_bps: number | null;
  unavailable: null | "not_on_sale" | "sold_out" | "own_event";
  publishable_key: string;
  seller_account_id: string | null;
  order: { id: string; status: string } | null;
  reservation: HeldPlace | null;
};

export type TicketOrder = {
  id: string;
  status: "pending" | "paid" | "canceled" | "refunded";
  amount_cents: number;
  currency: string;
  vat_cents: number;
  vat_rate_bps: number | null;
  seller_name: string;
  invoice_number: string | null;
  paid_at: string | null;
  event: TicketPage["event"] | null;
};

export function formatTicketDate(event: TicketPage["event"], locale: string): string {
  return formatDateRange(
    {
      startsAt: new Date(event.starts_at),
      endsAt: new Date(event.ends_at),
      timeZone: parseTimeZone(event.timezone),
      isAllDay: event.is_all_day,
    },
    locale,
  );
}

export function fetchTicket(eventId: string): Promise<TicketPage> {
  return coreRequest(`/v1/events/${encodeURIComponent(eventId)}/ticket`);
}

export function startOrder(
  eventId: string,
  amountCents: number,
  locale: string,
): Promise<{ order_id: string; client_secret: string }> {
  return coreRequest(`/v1/events/${encodeURIComponent(eventId)}/orders`, {
    method: "POST",
    json: { amount_cents: amountCents, locale },
  });
}

export function fetchOrder(orderId: string): Promise<TicketOrder> {
  return coreRequest(`/v1/orders/${encodeURIComponent(orderId)}`);
}

export type EventSales = {
  event: { id: string; name: string; mode: TicketMode | null };
  /** 0: no limit. */
  places: number;
  sales: {
    count: number;
    visitors_cents: number;
    commission_cents: number;
    seller_cents: number;
    payout_from: string | null;
  };
  orders: {
    id: string;
    name: string | null;
    status: "paid" | "refunded";
    amount_cents: number;
    commission_cents: number;
    seller_cents: number;
    payout: "waiting" | "pending" | "in_transit" | "paid" | "failed" | "canceled" | null;
  }[];
  reservations: {
    id: string;
    code: string;
    name: string | null;
    status: "reserved" | "paid" | "canceled";
    amount_cents: number | null;
    currency: string;
  }[];
};

export function fetchSales(eventId: string): Promise<EventSales> {
  return coreRequest(`/v1/events/${encodeURIComponent(eventId)}/sales`);
}

export function reservePlace(
  eventId: string,
  amountCents: number | null,
  locale: string,
): Promise<HeldPlace> {
  return coreRequest(`/v1/events/${encodeURIComponent(eventId)}/reservations`, {
    method: "POST",
    json: { amount_cents: amountCents, locale },
  });
}

export function confirmReservation(id: string): Promise<void> {
  return coreRequest(`/v1/reservations/${encodeURIComponent(id)}/paid`, { method: "POST" });
}

export function cancelReservation(id: string): Promise<void> {
  return coreRequest(`/v1/reservations/${encodeURIComponent(id)}/cancel`, { method: "POST" });
}
