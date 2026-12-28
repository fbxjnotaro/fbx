import { useEffect, useState } from "react";
import { lookupApproximateArea, reverseGeocode } from "@/lib/map-home/location";
import type { LatLng, SearchArea } from "@/lib/map-home/types";
import { homeArea } from "@/lib/map-home/use-profile";
import { fetchProfile } from "@/lib/profile-api";
import { roundedPoint } from "./plus-api";

export function zoneQuery(point: LatLng): string {
  return new URLSearchParams(roundedPoint(point)).toString();
}

function pointFrom(lat: string | null, lng: string | null): LatLng | null {
  if (!lat || !lng) {
    return null;
  }
  const point = { lat: Number(lat), lng: Number(lng) };
  return Math.abs(point.lat) <= 90 && Math.abs(point.lng) <= 180 ? point : null;
}

async function startingZone(point: LatLng | null): Promise<SearchArea> {
  if (point) {
    return { center: point, label: null, mode: "manual" };
  }
  const home = await fetchProfile().then(
    (profile) => homeArea({ status: "ready", profile }),
    () => null,
  );
  return home ?? lookupApproximateArea();
}

/** Zone of the sale: the map area in the URL, else the profile address, else the IP area. */
export function usePlusZone(
  enabled: boolean,
  params: { get: (name: string) => string | null },
  locale: string,
) {
  const [zone, setZone] = useState<SearchArea | null>(null);
  const lat = params.get("lat");
  const lng = params.get("lng");

  useEffect(() => {
    if (!enabled) {
      return;
    }
    let live = true;
    void startingZone(pointFrom(lat, lng)).then(async (found) => {
      if (!live) {
        return;
      }
      setZone(found);
      if (found.label !== null || found.isFallback) {
        return;
      }
      const label = await reverseGeocode(found.center, locale);
      if (live && label) {
        setZone((current) => (current === found ? { ...found, label } : current));
      }
    });
    return () => {
      live = false;
    };
  }, [enabled, lat, lng, locale]);

  return { zone, setZone };
}
