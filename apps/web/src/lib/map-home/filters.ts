import type { Benefit, DiscoveryEvent, Filters } from "./types";

export const NO_FILTERS: Filters = { kind: null, benefits: new Set(), query: "" };

export function hasBenefit(event: DiscoveryEvent, benefit: Benefit): boolean {
  return benefit === "freeEntry"
    ? event.price.kind === "free"
    : event.perks.includes(benefit);
}

export function benefitsOf(event: DiscoveryEvent): Benefit[] {
  const benefits: Benefit[] = event.price.kind === "free" ? ["freeEntry"] : [];
  return [...benefits, ...event.perks];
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
