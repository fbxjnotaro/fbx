import { useEffect, useState } from "react";
import { searchEvents, type EventsResult } from "./events-api";
import type { SearchArea } from "./types";

export type EventsStatus = "loading" | "ready" | "error";

type Settled = { key: string; outcome: { ok: true; data: EventsResult } | { ok: false } };

const requestKey = (lat: number, lng: number, radiusKm: number, attempt: number) =>
  `${lat},${lng},${radiusKm},${attempt}`;

/**
 * Fetches events for the current search area. While a new request is in flight the
 * previous result stays visible, so the map and list do not flash empty.
 */
export function useDiscoveryEvents(area: SearchArea | null, radiusKm: number) {
  const [settled, setSettled] = useState<Settled | null>(null);
  const [attempt, setAttempt] = useState(0);
  const lat = area?.center.lat;
  const lng = area?.center.lng;

  useEffect(() => {
    if (lat === undefined || lng === undefined) {
      return;
    }
    const key = requestKey(lat, lng, radiusKm, attempt);
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      searchEvents({ lat, lng }, radiusKm, controller.signal)
        .then((data) => setSettled({ key, outcome: { ok: true, data } }))
        .catch(() => {
          if (!controller.signal.aborted) {
            setSettled({ key, outcome: { ok: false } });
          }
        });
    }, 250);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [lat, lng, radiusKm, attempt]);

  const key =
    lat === undefined || lng === undefined ? null : requestKey(lat, lng, radiusKm, attempt);
  const status: EventsStatus =
    key !== null && settled?.key === key ? (settled.outcome.ok ? "ready" : "error") : "loading";
  const data = status !== "error" && settled?.outcome.ok ? settled.outcome.data : null;

  return { status, data, retry: () => setAttempt((value) => value + 1) };
}
