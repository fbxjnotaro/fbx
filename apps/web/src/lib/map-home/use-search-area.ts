import { useEffect, useState } from "react";
import {
  geocodePlace,
  lookupApproximateArea,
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

export type SearchAreaControls = {
  /** Null until the IP lookup settles (or the user picks an area first). */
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

export function useSearchArea(locale: string): SearchAreaControls {
  const [area, setArea] = useState<SearchArea | null>(null);
  const [radiusKm, setRadiusKm] = useState(DEFAULT_RADIUS_KM);
  const [precise, setPrecise] = useState<PreciseStatus>("idle");

  useEffect(() => {
    let cancelled = false;
    void lookupApproximateArea().then((approximate) => {
      if (!cancelled) {
        setArea((current) => current ?? approximate);
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  function moveTo(next: SearchArea) {
    setArea(next);
    if (next.label !== null) {
      return;
    }
    void reverseGeocode(next.center, locale).then((label) => {
      if (label) {
        setArea((current) =>
          current?.center.lat === next.center.lat &&
          current.center.lng === next.center.lng &&
          current.mode === next.mode
            ? { ...current, label }
            : current,
        );
      }
    });
  }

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

  return {
    area,
    radiusKm,
    precise,
    setRadius: (km) => setRadiusKm(clampRadius(km)),
    requestPrecise,
    searchPlace,
    exploreAt: (center) => moveTo({ center, label: null, mode: "manual" }),
  };
}
