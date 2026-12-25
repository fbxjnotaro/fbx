import type { Benefit, DiscoveryEvent, Filters } from "./types";

export const NO_FILTERS: Filters = { kind: null, benefits: new Set(), query: "" };

const BENEFIT_TAGS: Record<Benefit, string> = {
  freeEntry: "free_entry",
  freeFood: "free_food",
  freeDrinks: "free_drink",
};

export function hasBenefit(event: DiscoveryEvent, benefit: Benefit): boolean {
  return benefit === "freeEntry"
    ? event.price.kind === "free"
    : event.perks.includes(benefit);
}

export function benefitsOf(event: DiscoveryEvent): Benefit[] {
  const benefits: Benefit[] = event.price.kind === "free" ? ["freeEntry"] : [];
  return [...benefits, ...event.perks];
}

/** Same rule as Core's `tags` search: the event has at least one of the tags. */
export function matchesAnyTag(event: DiscoveryEvent, tags: readonly string[]): boolean {
  const own = [event.kind, ...benefitsOf(event).map((benefit) => BENEFIT_TAGS[benefit])];
  return own.some((tag) => tag !== null && tags.includes(tag));
}

/** Active filters combine by intersection; the map and the list render the same result. */
export function filterEvents(
  events: readonly DiscoveryEvent[],
  filters: Filters,
): DiscoveryEvent[] {
  const query = filters.query.trim().toLocaleLowerCase();
  return events.filter(
    (event) =>
      (filters.kind === null || event.kind === filters.kind) &&
      [...filters.benefits].every((benefit) => hasBenefit(event, benefit)) &&
      (query === "" ||
        `${event.title} ${event.venue} ${event.description}`
          .toLocaleLowerCase()
          .includes(query)),
  );
}

export function hasActiveFilters(filters: Filters): boolean {
  return filters.kind !== null || filters.benefits.size > 0 || filters.query.trim() !== "";
}
