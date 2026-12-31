import { TICKET_MODES } from "@/lib/tickets/tickets-api";
import { matchesAnyTag } from "./filters";
import { demoEventsAround } from "./mock-events";
import { distanceKm } from "./location";
import type {
  Benefit,
  DiscoveryEvent,
  EventKind,
  EventSource,
  LatLng,
  Perk,
  Price,
} from "./types";

export type EventsResult = {
  events: DiscoveryEvent[];
  origin: "core" | "demo";
};

/**
 * Demo events never reach production builds. In `next dev` they stand in when Core
 * is unreachable or has no events in the area, so the screen stays reviewable.
 * `?demo=off` shows Core's real empty and error states in dev.
 */
function demoAllowed(): boolean {
  return (
    process.env.NODE_ENV === "development" &&
    new URLSearchParams(window.location.search).get("demo") !== "off"
  );
}

type Json = Record<string, unknown>;

const CORE_TAGS: Record<string, { kind: EventKind } | { benefit: Benefit }> = {
  sport: { kind: "sport" },
  sports: { kind: "sport" },
  fitness: { kind: "fitness" },
  wellness: { kind: "wellness" },
  community: { kind: "community" },
  free_entry: { benefit: "freeEntry" },
  free_food: { benefit: "freeFood" },
  free_drink: { benefit: "freeDrinks" },
  free_drinks: { benefit: "freeDrinks" },
};

function readTags(raw: unknown): { kind: EventKind | null; benefits: Set<Benefit> } {
  const tags = Array.isArray(raw) ? raw : [];
  let kind: EventKind | null = null;
  const benefits = new Set<Benefit>();
  for (const tag of tags) {
    if (typeof tag !== "string") {
      continue;
    }
    const meaning = CORE_TAGS[tag.trim().toLowerCase().replace(/[\s-]+/g, "_")];
    if (meaning && "kind" in meaning) {
      kind ??= meaning.kind;
    } else if (meaning) {
      benefits.add(meaning.benefit);
    }
  }
  return { kind, benefits };
}

function parseDate(value: unknown): Date | null {
  if (typeof value !== "string") {
    return null;
  }
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

function parsePrice(event: Json, isFree: boolean): Price {
  if (isFree) {
    return { kind: "free" };
  }
  if (typeof event.price_cents === "number" && event.price_cents > 0) {
    return {
      kind: "paid",
      amount: event.price_cents / 100,
      currency: typeof event.currency === "string" ? event.currency : "CHF",
    };
  }
  return { kind: "unknown" };
}

function parseSource(event: Json): EventSource {
  const addedByAdmin = event.added_by_admin === true;
  if (typeof event.source_url === "string" && URL.canParse(event.source_url)) {
    return {
      kind: "imported",
      name:
        typeof event.source_name === "string" && event.source_name
          ? event.source_name
          : new URL(event.source_url).hostname,
      organizerUrl: event.source_url,
      addedByAdmin,
    };
  }
  const host = (event.host ?? {}) as Json;
  return {
    kind: "functionalbox",
    host: typeof host.name === "string" && host.name !== "Unknown" ? host.name : "",
    addedByAdmin,
  };
}

/** Events without a time zone carry UTC. fbx starts in Switzerland, so they read in Swiss time. */
export function parseTimeZone(value: unknown): string {
  return typeof value === "string" && value && value !== "UTC" ? value : "Europe/Zurich";
}

/** `center` is what the distance is measured from; without one the distance is 0. */
export function parseCoreEvent(raw: unknown, center?: LatLng): DiscoveryEvent | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const event = raw as Json;
  const startsAt = parseDate(event.start_time);
  if (
    typeof event.id !== "string" ||
    typeof event.title !== "string" ||
    typeof event.latitude !== "number" ||
    typeof event.longitude !== "number" ||
    !startsAt
  ) {
    return null;
  }
  const position = { lat: event.latitude, lng: event.longitude };
  const { kind, benefits } = readTags(event.tags);
  const perks = [...benefits].filter((b): b is Perk => b !== "freeEntry");
  return {
    id: event.id,
    pageId: typeof event.page_id === "string" ? event.page_id : null,
    kind,
    title: event.title,
    description: typeof event.description === "string" ? event.description : "",
    venue: typeof event.venue === "string" ? event.venue : "",
    position,
    distanceKm: center ? distanceKm(center, position) : 0,
    startsAt,
    endsAt: parseDate(event.end_time) ?? startsAt,
    timeZone: parseTimeZone(event.timezone),
    isAllDay: event.is_all_day === true,
    price: parsePrice(event, benefits.has("freeEntry")),
    perks,
    offer: typeof event.free_offer === "string" && event.free_offer ? event.free_offer : null,
    offerHidden: event.free_offer === null,
    source: parseSource(event),
    isDemo: false,
    ticket: parseTicket(event.ticket),
  };
}

function parseTicket(raw: unknown): DiscoveryEvent["ticket"] {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const ticket = raw as Json;
  const mode = TICKET_MODES.find((known) => known === ticket.mode);
  if (typeof ticket.event_id !== "string" || typeof ticket.seller_name !== "string" || !mode) {
    return null;
  }
  const shopUrl =
    typeof ticket.url === "string" && ticket.url.startsWith("https://") ? ticket.url : null;
  if (mode === "external" && !shopUrl) {
    return null;
  }
  return { eventId: ticket.event_id, mode, sellerName: ticket.seller_name, shopUrl };
}

const SEARCH_PAGE_SIZE = 100;

async function fetchCoreEvents(
  center: LatLng,
  radiusKm: number,
  tags: readonly string[],
  signal: AbortSignal,
): Promise<DiscoveryEvent[]> {
  const events: DiscoveryEvent[] = [];
  let offset = 0;
  for (;;) {
    const params = new URLSearchParams({
      lat: center.lat.toFixed(5),
      lng: center.lng.toFixed(5),
      radius: String(radiusKm),
      limit: String(SEARCH_PAGE_SIZE),
      offset: String(offset),
    });
    if (tags.length > 0) {
      params.set("tags", tags.join(","));
    }
    const response = await fetch(`/v1/events/search?${params}`, { signal });
    if (!response.ok) {
      throw new Error(`Core events search responded ${response.status}`);
    }
    const body = (await response.json()) as Json;
    if (!Array.isArray(body.events)) {
      throw new Error("Core events search returned an unexpected shape");
    }
    events.push(
      ...body.events
        .map((raw) => parseCoreEvent(raw, center))
        .filter((event): event is DiscoveryEvent => event !== null),
    );
    if (body.has_more !== true || body.events.length === 0) {
      return events;
    }
    offset += SEARCH_PAGE_SIZE;
  }
}

function demoEvents(center: LatLng, radiusKm: number, tags: readonly string[]): EventsResult {
  const events = demoEventsAround(center, radiusKm, new Date()).filter(
    (event) => tags.length === 0 || matchesAnyTag(event, tags),
  );
  return { events, origin: "demo" };
}

/** `tags` keeps events that have any of them; empty means every event. */
export async function searchEvents(
  center: LatLng,
  radiusKm: number,
  tags: readonly string[],
  signal: AbortSignal,
): Promise<EventsResult> {
  try {
    const events = await fetchCoreEvents(center, radiusKm, tags, signal);
    if (events.length === 0 && demoAllowed()) {
      return demoEvents(center, radiusKm, tags);
    }
    return { events, origin: "core" };
  } catch (error) {
    if (signal.aborted || !demoAllowed()) {
      throw error;
    }
    console.warn("Map Home: Core events unavailable, showing demo events.", error);
    return demoEvents(center, radiusKm, tags);
  }
}
