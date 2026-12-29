import { useEffect, useEffectEvent, useState } from "react";
import {
  DEFAULT_AREA,
  geocodePlace,
  requestPreciseLocation,
  reverseGeocode,
  type GeocodeResult,
  type PreciseLocationResult,
} from "./location";
import {
  DEFAULT_RADIUS_KM,
  MAX_RADIUS_KM,
  MIN_RADIUS_KM,
  type LatLng,
  type PreciseStatus,
  type SearchArea,
} from "./types";

/** The browser waits for an answer without a limit, so the map does not. */
const POSITION_WAIT_MS = 2_000;

export type SearchAreaControls = {
  /** Null while the browser position or the profile address may still arrive. */
  area: SearchArea | null;
  radiusKm: number;
  precise: PreciseStatus;
  setRadius: (km: number) => void;
  requestPrecise: () => Promise<PreciseLocationResult["status"]>;
  searchPlace: (query: string, signal?: AbortSignal) => Promise<GeocodeResult["status"]>;
  exploreAt: (center: LatLng) => void;
};

export function clampRadius(km: number): number {
  return Math.min(MAX_RADIUS_KM, Math.max(MIN_RADIUS_KM, Math.round(km)));
}

/**
 * Asks for the browser position on entry. Without one, or while the question stays open,
 * the center is the profile address, else the default area. `home` is undefined while the
 * profile loads.
 */
export function useSearchArea(locale: string, home: SearchArea | null | undefined): SearchAreaControls {
  const [chosen, setChosen] = useState<SearchArea | null>(null);
  const [waited, setWaited] = useState(false);
  const [radiusKm, setRadiusKm] = useState(DEFAULT_RADIUS_KM);
  const [precise, setPrecise] = useState<PreciseStatus>("requesting");

  function moveTo(next: SearchArea, unlessChosen = false) {
    setChosen((current) => (unlessChosen && current ? current : next));
    if (next.label !== null) {
      return;
    }
    void reverseGeocode(next.center, locale).then((label) => {
      if (label) {
        setChosen((current) =>
          current?.center.lat === next.center.lat &&
          current.center.lng === next.center.lng &&
          current.mode === next.mode
            ? { ...current, label }
            : current,
        );
      }
    });
  }

  const onEntryPosition = useEffectEvent((result: PreciseLocationResult) => {
    setPrecise(result.status);
    if (result.status === "granted") {
      moveTo({ center: result.center, label: null, mode: "precise" }, true);
    }
  });

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => setWaited(true), POSITION_WAIT_MS);
    void requestPreciseLocation().then((result) => {
      if (!cancelled) {
        onEntryPosition(result);
      }
    });
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, []);

  async function requestPrecise() {
    setPrecise("requesting");
    const result = await requestPreciseLocation();
    setPrecise(result.status);
    if (result.status === "granted") {
      moveTo({ center: result.center, label: null, mode: "precise" });
    }
    return result.status;
  }

  async function searchPlace(query: string, signal?: AbortSignal) {
    const result = await geocodePlace(query, locale, signal);
    if (signal?.aborted) {
      return result.status;
    }
    if (result.status === "found") {
      moveTo({ center: result.center, label: result.label, mode: "manual" });
    }
    return result.status;
  }

  const preciseRefused = precise === "denied" || precise === "unavailable";
  const start = home === undefined ? null : (home ?? DEFAULT_AREA);
  return {
    area: chosen ?? (preciseRefused || waited ? start : null),
    radiusKm,
    precise,
    setRadius: (km) => setRadiusKm(clampRadius(km)),
    requestPrecise,
    searchPlace,
    exploreAt: (center) => moveTo({ center, label: null, mode: "manual" }),
  };
}
