import type { AppLocale } from "@/i18n/routing";
import { coreRequest, coreUrl, type RowError } from "@/lib/core-api";
import type { EventKind } from "@/lib/map-home/types";

export type EventStatus = "draft" | "published" | "archived" | "pending_outreach";

/** Statuses an organizer picks in the form; `pending_outreach` is set by importers. */
export const ORGANIZER_STATUSES = ["draft", "published", "archived"] as const;
export type OrganizerStatus = (typeof ORGANIZER_STATUSES)[number];

/** Core `EventResponse` fields the organizer UI reads. Datetimes are UTC ISO strings. */
export type OrganizerEvent = {
  id: string;
  name: string;
  description: string;
  location: string;
  latitude: number | null;
  longitude: number | null;
  starts_at: string;
  ends_at: string;
  timezone: string;
  is_all_day: boolean;
  is_public: boolean;
  price_cents: number;
  currency: string;
  member_limit: number;
  kind: EventKind | null;
  tags: string[];
  free_entry: boolean;
  free_food: boolean;
  free_drink: boolean;
  status: EventStatus;
  source_locale: AppLocale;
  external_id: string | null;
};

/** Write body in Core's template keys. Naive datetimes are read in `timezone`. */
export type EventPayload = {
  title: string;
  description: string;
  kind: EventKind | null;
  tags: string;
  source_locale: AppLocale;
  location: string;
  latitude: number | null;
  longitude: number | null;
  from_datetime: string;
  to_datetime: string;
  timezone: string;
  is_all_day: boolean;
  member_limit: number;
  price_cents: number;
  currency: string;
  free_entry: boolean;
  free_food: boolean;
  free_drink: boolean;
  is_public: boolean;
  status: EventStatus;
};

export type BulkRow = {
  row: number;
  external_id: string | null;
  title: string;
  starts_at: string;
  status: EventStatus;
  action: "create" | "update";
};

export type BulkResult = {
  rows: BulkRow[];
  errors: RowError[];
  created: OrganizerEvent[];
  updated: OrganizerEvent[];
};

/** Mirrors Core's search filter: what Explore can show. */
export function isOnMap(event: OrganizerEvent): boolean {
  return (
    event.status === "published" &&
    event.is_public &&
    event.latitude !== null &&
    event.longitude !== null
  );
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

export function importEventsFile(file: File, dryRun: boolean): Promise<BulkResult> {
  const body = new FormData();
  body.append("file", file);
  return coreRequest(`/v1/events/bulk${dryRun ? "?dry_run=true" : ""}`, { method: "POST", body });
}

export function templateUrl(format: "csv" | "xlsx"): string {
  return coreUrl(`/v1/events/template?format=${format}`);
}

/** `YYYY-MM-DDTHH:mm` wall time of `iso` in `timeZone`, for datetime-local inputs. */
export function wallTime(iso: string, timeZone: string): string {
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
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}`;
}

export function formatEventTime(event: OrganizerEvent, locale: string): string {
  return new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeStyle: event.is_all_day ? undefined : "short",
    timeZone: event.timezone,
  }).format(new Date(event.starts_at));
}
