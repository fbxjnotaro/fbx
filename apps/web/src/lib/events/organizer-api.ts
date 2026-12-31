import type { AppLocale } from "@/i18n/routing";
import { coreRequest, type RowError } from "@/lib/core-api";
import { formatDateRange } from "@/lib/map-home/format";
import type { EventKind } from "@/lib/map-home/types";
import type { TicketMode } from "@/lib/tickets/tickets-api";

export type EventStatus = "draft" | "published" | "archived" | "pending_outreach";

export type UtcIso = string & { readonly __utcIso: unique symbol };
export type WallTime = string & { readonly __wallTime: unique symbol };

export const ORGANIZER_STATUSES = ["draft", "published", "archived"] as const;

export type EventSource = "user" | "imported" | "partner_feed";

export type MediaPlatform = "instagram" | "facebook" | "youtube";
export type MediaStatus = "pending" | "approved" | "rejected";
export type EventMedia = { url: string; platform: MediaPlatform; status: MediaStatus };

export type EventTickets = {
  mode: TicketMode;
  url: string | null;
  commission_bps: number | null;
  fee_on_top: boolean;
};

export type OrganizerEvent = {
  id: string;
  owner_id?: string;
  name: string;
  description: string;
  location: string;
  latitude: number | null;
  longitude: number | null;
  starts_at: UtcIso;
  ends_at: UtcIso;
  timezone: string;
  is_all_day: boolean;
  is_public: boolean;
  /** Null when the price is unknown. */
  price_cents: number | null;
  currency: string;
  member_limit: number;
  kind: EventKind | null;
  tags: string[];
  free_entry: boolean;
  /** Null without fbx Plus on somebody else's event. */
  free_food: boolean | null;
  free_drink: boolean | null;
  free_offer: string | null;
  status: EventStatus;
  on_map: boolean;
  has_page: boolean;
  /** Only in the answer for one event, and only for who can edit it. */
  media: EventMedia[] | null;
  source?: EventSource;
  source_locale: AppLocale;
  external_id: string | null;
  /** Like `media`: only for one event, and only for who can edit it. */
  tickets: EventTickets | null;
  /** Whether the list of tickets and reservations has a use: it sells, or somebody has a place. */
  has_sales: boolean;
};

export type EventPayload = {
  title: string;
  description: string;
  kind: EventKind | null;
  tags: string;
  source_locale: AppLocale;
  location: string;
  latitude: number | null;
  longitude: number | null;
  from_datetime: WallTime;
  to_datetime: WallTime;
  timezone: string;
  is_all_day: boolean;
  member_limit: number;
  price_cents: number | null;
  currency: string;
  free_entry: boolean;
  free_food: boolean;
  free_drink: boolean;
  free_offer: string;
  is_public: boolean;
  status: EventStatus;
  media_urls: string[];
  media_rules_accepted: boolean;
  /** Left out: unchanged. Null: no tickets. */
  tickets?: Partial<EventTickets> | null;
};

type BulkRow = {
  row: number;
  external_id: string | null;
  title: string;
  starts_at: UtcIso;
  status: EventStatus;
  action: "create" | "update";
};

export type BulkResult = {
  rows: BulkRow[];
  errors: RowError[];
  created: OrganizerEvent[];
  updated: OrganizerEvent[];
};

export function isOnMap(event: OrganizerEvent): boolean {
  return event.on_map;
}

export function listMyEvents(): Promise<OrganizerEvent[]> {
  return coreRequest("/v1/events?mine=true");
}

export function getEvent(id: string): Promise<OrganizerEvent> {
  return coreRequest(`/v1/events/${encodeURIComponent(id)}`);
}

export function createEvent(payload: EventPayload): Promise<OrganizerEvent> {
  return coreRequest("/v1/events", { method: "POST", json: payload });
}

export function updateEvent(id: string, payload: EventPayload): Promise<OrganizerEvent> {
  return coreRequest(`/v1/events/${encodeURIComponent(id)}`, { method: "PATCH", json: payload });
}

export function deleteEvent(id: string): Promise<void> {
  return coreRequest(`/v1/events/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function bulkDeleteEvents(ids: string[]): Promise<{ deleted: number }> {
  return coreRequest("/v1/events/bulk-delete", { method: "POST", json: { ids } });
}

export function importEventsFile(
  file: File,
  dryRun: boolean,
  source: EventSource = "user",
): Promise<BulkResult> {
  const body = new FormData();
  body.append("file", file);
  const params = new URLSearchParams({ source });
  if (dryRun) params.set("dry_run", "true");
  return coreRequest(`/v1/events/bulk?${params}`, { method: "POST", body });
}

export function templateUrl(format: "csv" | "xlsx"): string {
  return `/v1/events/template?format=${format}`;
}

export function wallTime(iso: string, timeZone: string): WallTime {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-CA", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    })
      .formatToParts(new Date(iso))
      .map((part) => [part.type, part.value]),
  );
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}` as WallTime;
}

export function formatEventTime(event: OrganizerEvent, locale: string): string {
  const startsAt = new Date(event.starts_at);
  if (event.is_all_day) {
    const endsAt = new Date(event.ends_at);
    return formatDateRange(
      { startsAt, endsAt, timeZone: event.timezone, isAllDay: true },
      locale,
    );
  }
  return new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: event.timezone,
  }).format(startsAt);
}
