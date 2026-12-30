import type { TicketMode } from "@/lib/tickets/tickets-api";

export type LatLng = { lat: number; lng: number };

export const EVENT_KINDS = ["sport", "fitness", "wellness", "community"] as const;
export type EventKind = (typeof EVENT_KINDS)[number];

export type KindKey = EventKind | "unclassified";

export const KIND_GLYPHS: Record<KindKey, string> = {
  sport: "↗",
  fitness: "▲",
  wellness: "◇",
  community: "+",
  unclassified: "•",
};

export function kindKey(kind: EventKind | null): KindKey {
  return kind ?? "unclassified";
}

export const BENEFITS = ["freeEntry", "freeFood", "freeDrinks"] as const;
export type Benefit = (typeof BENEFITS)[number];
/** Free entry follows from the price; food and drinks are perks a paid event can still offer. */
export type Perk = Exclude<Benefit, "freeEntry">;

export type Price =
  | { kind: "free" }
  | { kind: "paid"; amount: number; currency: string }
  | { kind: "unknown" };

export type EventSource =
  | { kind: "functionalbox"; host: string; addedByAdmin?: boolean }
  | { kind: "imported"; name: string; organizerUrl: string | null; addedByAdmin?: boolean };

export type DiscoveryEvent = {
  id: string;
  /** Opens the public page. Demo events have none. */
  pageId: string | null;
  kind: EventKind | null;
  title: string;
  description: string;
  venue: string;
  position: LatLng;
  distanceKm: number;
  startsAt: Date;
  endsAt: Date;
  /** Where the event takes place, so its times read the same from anywhere. */
  timeZone: string;
  isAllDay: boolean;
  price: Price;
  perks: readonly Perk[];
  /** What is free and on which conditions. */
  offer: string | null;
  /** Core keeps free food and drinks from accounts without fbx Plus, the same way on every event. */
  offerHidden: boolean;
  source: EventSource;
  isDemo: boolean;
  /** `shopUrl` is the organizer's own ticket shop. Without it, the ticket page on fbx takes over. */
  ticket: { eventId: string; mode: TicketMode; sellerName: string; shopUrl: string | null } | null;
};

export const MIN_RADIUS_KM = 1;
export const MAX_RADIUS_KM = 100;
export const DEFAULT_RADIUS_KM = 10;
export const RADIUS_STEPS_KM = [10, 25, 50, 100] as const;
/** With fewer events than this, the map offers a wider search. */
export const FEW_EVENTS = 5;

/** The next step up, or null at the widest. */
export function widerRadius(km: number): number | null {
  return RADIUS_STEPS_KM.find((step) => step > km) ?? null;
}

export type LocationMode = "default" | "precise" | "manual" | "address";

export type SearchArea = {
  center: LatLng;
  /** Place name when known; the UI falls back to a mode-specific label. */
  label: string | null;
  mode: LocationMode;
};

export type PreciseStatus = "idle" | "requesting" | "granted" | "denied" | "unavailable";

export type SortMode = "recommended" | "distance" | "date";

export type Filters = {
  kind: EventKind | null;
  benefits: ReadonlySet<Benefit>;
  query: string;
};

export const INTERESTS = ["sport", "fitness", "wellness", "freeFoodDrinks"] as const;
export type Interest = (typeof INTERESTS)[number];

/** Profile values Core accepts; they are also search tags. One toggle covers free food and drinks. */
export const INTEREST_TAGS: Record<Interest, readonly string[]> = {
  sport: ["sport"],
  fitness: ["fitness"],
  wellness: ["wellness"],
  freeFoodDrinks: ["free_food", "free_drink"],
};
