import { useEffect, useState } from "react";
import type { LatLng } from "@/lib/map-home/types";
import { fetchMyPlus, fetchOffers, roundedPoint, type MyPlus, type PlusOffers } from "./plus-api";

export type PlusData = { offers: PlusOffers; mine: MyPlus | null };

/** Prices for everyone; with a session also the account's plan and the count around `point`. */
export function usePlusOffers(enabled: boolean, signedIn: boolean, point: LatLng | null) {
  const [settled, setSettled] = useState<{ key: string; failed: boolean } | null>(null);
  const [data, setData] = useState<PlusData | null>(null);
  const [attempt, setAttempt] = useState(0);
  const { lat, lng } = point ? roundedPoint(point) : { lat: null, lng: null };
  const key = `${signedIn},${lat},${lng},${attempt}`;

  useEffect(() => {
    if (!enabled) {
      return;
    }
    let live = true;
    const center = lat === null ? null : { lat: Number(lat), lng: Number(lng) };
    Promise.all([fetchOffers(center), signedIn ? fetchMyPlus() : null]).then(
      ([offers, mine]) => {
        if (live) {
          setData({ offers, mine });
          setSettled({ key, failed: false });
        }
      },
      () => {
        if (live) {
          setSettled({ key, failed: true });
        }
      },
    );
    return () => {
      live = false;
    };
  }, [enabled, signedIn, lat, lng, key]);

  const current = settled?.key === key;
  return {
    data,
    failed: current && settled.failed,
    /** The count belongs to the previous point while a new one loads. */
    updating: !current,
    retry: () => setAttempt((value) => value + 1),
  };
}
