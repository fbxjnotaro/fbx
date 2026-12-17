import type { DiscoveryEvent, Preferences, SortMode } from "./types";

/** Preferences reorder "For you"; they never hide events. */
function forYouScore(event: DiscoveryEvent, preferences: Preferences): number {
  const interested = event.kind !== null && preferences.interests.includes(event.kind);
  const perkMatch = preferences.prioritizePerks && event.perks.length > 0;
  return Number(interested) + Number(perkMatch);
}

const byDistance = (a: DiscoveryEvent, b: DiscoveryEvent) => a.distanceKm - b.distanceKm;
const byStart = (a: DiscoveryEvent, b: DiscoveryEvent) =>
  a.startsAt.getTime() - b.startsAt.getTime();

export function sortEvents(
  events: readonly DiscoveryEvent[],
  mode: SortMode,
  preferences: Preferences,
): DiscoveryEvent[] {
  const compare: Record<SortMode, (a: DiscoveryEvent, b: DiscoveryEvent) => number> = {
    recommended: (a, b) =>
      forYouScore(b, preferences) - forYouScore(a, preferences) || byDistance(a, b),
    distance: (a, b) => byDistance(a, b) || byStart(a, b),
    date: (a, b) => byStart(a, b) || byDistance(a, b),
  };
  return [...events].sort(compare[mode]);
}
