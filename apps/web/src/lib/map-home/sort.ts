import { matchesAnyTag } from "./filters";
import type { DiscoveryEvent, SortMode } from "./types";

const byDistance = (a: DiscoveryEvent, b: DiscoveryEvent) => a.distanceKm - b.distanceKm;
const byStart = (a: DiscoveryEvent, b: DiscoveryEvent) =>
  a.startsAt.getTime() - b.startsAt.getTime();

export function sortEvents(
  events: readonly DiscoveryEvent[],
  mode: SortMode,
  interestTags: readonly string[],
): DiscoveryEvent[] {
  const forYou = (event: DiscoveryEvent) => Number(matchesAnyTag(event, interestTags));
  const compare: Record<SortMode, (a: DiscoveryEvent, b: DiscoveryEvent) => number> = {
    recommended: (a, b) => forYou(b) - forYou(a) || byDistance(a, b),
    distance: (a, b) => byDistance(a, b) || byStart(a, b),
    date: (a, b) => byStart(a, b) || byDistance(a, b),
  };
  return [...events].sort(compare[mode]);
}
