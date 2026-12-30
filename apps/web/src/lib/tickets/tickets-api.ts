import { coreRequest } from "@/lib/core-api";
import { parseTimeZone } from "@/lib/map-home/events-api";
import { formatDateRange } from "@/lib/map-home/format";

export type TicketPage = {
  event: {
    id: string;
    name: string;
    starts_at: string;
    ends_at: string;
    timezone: string;
    location: string;
  };
  /** Null when the event has no known price. Such an event is not on sale. */
  price_cents: number | null;
  currency: string;
  seller_name: string;
  vat_rate_bps: number | null;
  unavailable: null | "not_on_sale" | "sold_out" | "own_event";
  publishable_key: string;
  seller_account_id: string | null;
  order: { id: string; status: string } | null;
};

export type TicketOrder = {
  id: string;
  status: "pending" | "paid" | "canceled";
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
      isAllDay: false,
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
