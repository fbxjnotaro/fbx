import { demoEventsAround } from "./mock-events";
import { distanceKm } from "./location";
import type { Benefit, DiscoveryEvent, EventKind, LatLng, Perk } from "./types";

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

/** Core search tags: the event kind, its `free_*` flags, then organizer tags. */
const CORE_TAGS: Record<string, { kind: EventKind } | { benefit: Benefit }> = {
  sport: { kind: "sport" },
  sports: { kind: "sport" },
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

function parseCoreEvent(raw: unknown, center: LatLng): DiscoveryEvent | null {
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
  const host = (event.host ?? {}) as Json;
  const perks = [...benefits].filter((b): b is Perk => b !== "freeEntry");
  return {
    id: event.id,
    kind,
    title: event.title,
    description: typeof event.description === "string" ? event.description : "",
    venue: typeof event.venue === "string" ? event.venue : "",
    position,
    distanceKm: distanceKm(center, position),
    startsAt,
    endsAt: parseDate(event.end_time) ?? startsAt,
    price: benefits.has("freeEntry") ? { kind: "free" } : { kind: "unknown" },
    perks,
    conditions: null,
    source: {
      kind: "functionalbox",
      host: typeof host.name === "string" && host.name !== "Unknown" ? host.name : "",
    },
    isDemo: false,
  };
}

async function fetchCoreEvents(
  center: LatLng,
  radiusKm: number,
  signal: AbortSignal,
): Promise<DiscoveryEvent[]> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");
  if (!apiUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not set");
  }
  const params = new URLSearchParams({
    lat: center.lat.toFixed(5),
    lng: center.lng.toFixed(5),
    radius: String(radiusKm),
    limit: "100",
  });
  const response = await fetch(`${apiUrl}/v1/events/search?${params}`, { signal });
  if (!response.ok) {
    throw new Error(`Core events search responded ${response.status}`);
  }
  const body = (await response.json()) as Json;
  if (!Array.isArray(body.events)) {
    throw new Error("Core events search returned an unexpected shape");
  }
  return body.events
    .map((raw) => parseCoreEvent(raw, center))
    .filter((event): event is DiscoveryEvent => event !== null);
}

export async function searchEvents(
  center: LatLng,
  radiusKm: number,
  signal: AbortSignal,
): Promise<EventsResult> {
  try {
    const events = await fetchCoreEvents(center, radiusKm, signal);
    if (events.length === 0 && demoAllowed()) {
      return { events: demoEventsAround(center, radiusKm, new Date()), origin: "demo" };
    }
    return { events, origin: "core" };
  } catch (error) {
    if (signal.aborted || !demoAllowed()) {
      throw error;
    }
    console.warn("Map Home: Core events unavailable, showing demo events.", error);
    return { events: demoEventsAround(center, radiusKm, new Date()), origin: "demo" };
  }
}
