export type LatLng = { lat: number; lng: number };

export const EVENT_KINDS = ["sport", "wellness", "community"] as const;
export type EventKind = (typeof EVENT_KINDS)[number];

/** Core events carry no category yet; they render as "unclassified". */
export type KindKey = EventKind | "unclassified";

export const KIND_GLYPHS: Record<KindKey, string> = {
  sport: "↗",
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
  | { kind: "functionalbox"; host: string }
  | { kind: "imported"; name: string; organizerUrl: string | null };

export type DiscoveryEvent = {
  id: string;
  kind: EventKind | null;
  title: string;
  description: string;
  venue: string;
  position: LatLng;
  distanceKm: number;
  startsAt: Date;
  endsAt: Date;
  price: Price;
  perks: readonly Perk[];
  conditions: string | null;
  source: EventSource;
  isDemo: boolean;
};

export const MIN_RADIUS_KM = 1;
export const MAX_RADIUS_KM = 10;
export const DEFAULT_RADIUS_KM = 10;

export type LocationMode = "approximate" | "precise" | "manual";

export type SearchArea = {
  center: LatLng;
  /** Place name when known; the UI falls back to a mode-specific label. */
  label: string | null;
  mode: LocationMode;
  /** IP lookup failed; center is the product default, not a detected city. */
  isFallback?: boolean;
};

export type PreciseStatus = "idle" | "requesting" | "granted" | "denied" | "unavailable";

export type SortMode = "recommended" | "distance" | "date";

export type Filters = {
  kind: EventKind | null;
  benefits: ReadonlySet<Benefit>;
  query: string;
};

export type Preferences = {
  interests: readonly EventKind[];
  prioritizePerks: boolean;
};
