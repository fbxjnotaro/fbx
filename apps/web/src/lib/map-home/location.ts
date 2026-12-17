import { MAX_RADIUS_KM, type LatLng, type SearchArea } from "./types";

/** Product default when every IP provider fails — not a detected city. */
export const DEFAULT_AREA: SearchArea = {
  center: { lat: 47.2266, lng: 8.8184 },
  label: null,
  mode: "approximate",
  isFallback: true,
};

const EARTH_RADIUS_KM = 6371;
const toRadians = (degrees: number) => (degrees * Math.PI) / 180;

export function distanceKm(a: LatLng, b: LatLng): number {
  const dLat = toRadians(b.lat - a.lat);
  const dLng = toRadians(b.lng - a.lng);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRadians(a.lat)) * Math.cos(toRadians(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
}

export type OutsideAreaProposal = { expandToKm: number | null };

/** Null while the map view stays inside the search circle; otherwise what the user may confirm. */
export function outsideAreaProposal(
  center: LatLng,
  radiusKm: number,
  view: LatLng,
): OutsideAreaProposal | null {
  const away = distanceKm(center, view);
  if (away <= radiusKm) {
    return null;
  }
  const needed = Math.ceil(away);
  return { expandToKm: needed <= MAX_RADIUS_KM ? needed : null };
}

export function offsetByKm(origin: LatLng, northKm: number, eastKm: number): LatLng {
  const lat = origin.lat + northKm / 110.574;
  const lng = origin.lng + eastKm / (111.32 * Math.cos(toRadians(origin.lat)));
  return { lat, lng };
}

function toCoordinate(value: unknown): number | null {
  const parsed = typeof value === "string" ? Number.parseFloat(value) : value;
  return typeof parsed === "number" && Number.isFinite(parsed) ? parsed : null;
}

function toLatLng(lat: unknown, lng: unknown): LatLng | null {
  const parsedLat = toCoordinate(lat);
  const parsedLng = toCoordinate(lng);
  if (parsedLat === null || parsedLng === null) {
    return null;
  }
  if (Math.abs(parsedLat) > 90 || Math.abs(parsedLng) > 180) {
    return null;
  }
  return { lat: parsedLat, lng: parsedLng };
}

const nonEmpty = (value: unknown): string | null =>
  typeof value === "string" && value.trim() !== "" ? value.trim() : null;

type Json = Record<string, unknown>;

/** AbortSignal.any / timeout are missing on older Safari that Next 16 still targets. */
function abortAfter(timeoutMs: number, signal?: AbortSignal): AbortSignal {
  if (!signal && typeof AbortSignal.timeout === "function") {
    return AbortSignal.timeout(timeoutMs);
  }
  if (
    signal &&
    typeof AbortSignal.any === "function" &&
    typeof AbortSignal.timeout === "function"
  ) {
    return AbortSignal.any([AbortSignal.timeout(timeoutMs), signal]);
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const onAbort = () => {
    clearTimeout(timer);
    controller.abort();
  };
  if (signal) {
    if (signal.aborted) {
      onAbort();
    } else {
      signal.addEventListener("abort", onAbort, { once: true });
    }
  }
  controller.signal.addEventListener(
    "abort",
    () => {
      clearTimeout(timer);
      signal?.removeEventListener("abort", onAbort);
    },
    { once: true },
  );
  return controller.signal;
}

async function getJson(
  url: string,
  timeoutMs: number,
  signal?: AbortSignal,
): Promise<unknown> {
  const response = await fetch(url, {
    signal: abortAfter(timeoutMs, signal),
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`${url} responded ${response.status}`);
  }
  return response.json();
}

/** Free IP geolocation services, tried in order. ipapi.co answers 200 with `{error: true}` when rate limited. */
const IP_PROVIDERS: { url: string; parse: (body: Json) => SearchArea | null }[] = [
  {
    url: "https://ipapi.co/json/",
    parse: (body) => {
      const center = body.error ? null : toLatLng(body.latitude, body.longitude);
      return center && { center, label: nonEmpty(body.city), mode: "approximate" };
    },
  },
  {
    url: "https://get.geojs.io/v1/ip/geo.json",
    parse: (body) => {
      const center = toLatLng(body.latitude, body.longitude);
      return center && { center, label: nonEmpty(body.city), mode: "approximate" };
    },
  },
  {
    url: "https://ipwho.is/",
    parse: (body) => {
      const center = body.success === false ? null : toLatLng(body.latitude, body.longitude);
      return center && { center, label: nonEmpty(body.city), mode: "approximate" };
    },
  },
];

export async function lookupApproximateArea(): Promise<SearchArea> {
  for (const provider of IP_PROVIDERS) {
    try {
      const body = await getJson(provider.url, 4000);
      const area = body && typeof body === "object" ? provider.parse(body as Json) : null;
      if (area) {
        return area;
      }
    } catch {
      // Try the next provider.
    }
  }
  return DEFAULT_AREA;
}

export type PreciseLocationResult =
  | { status: "granted"; center: LatLng }
  | { status: "denied" }
  | { status: "unavailable" };

export function requestPreciseLocation(): Promise<PreciseLocationResult> {
  if (typeof navigator === "undefined" || !navigator.geolocation) {
    return Promise.resolve({ status: "unavailable" });
  }
  return new Promise((resolve) => {
    navigator.geolocation.getCurrentPosition(
      (position) =>
        resolve({
          status: "granted",
          center: { lat: position.coords.latitude, lng: position.coords.longitude },
        }),
      (error) =>
        resolve({
          status: error.code === error.PERMISSION_DENIED ? "denied" : "unavailable",
        }),
      { enableHighAccuracy: false, timeout: 10_000, maximumAge: 300_000 },
    );
  });
}

const NOMINATIM = "https://nominatim.openstreetmap.org";

/** Postcode results are named by their number, so prefer the settlement from the address. */
function placeName(result: Json): string | null {
  const address = (result.address ?? {}) as Json;
  return (
    nonEmpty(address.city) ??
    nonEmpty(address.town) ??
    nonEmpty(address.village) ??
    nonEmpty(address.municipality) ??
    nonEmpty(result.name) ??
    nonEmpty(String(result.display_name ?? "").split(",")[0])
  );
}

export type GeocodeResult =
  | { status: "found"; center: LatLng; label: string }
  | { status: "notFound" }
  | { status: "failed" };

export async function geocodePlace(
  query: string,
  locale: string,
  signal?: AbortSignal,
): Promise<GeocodeResult> {
  const params = new URLSearchParams({
    q: query,
    format: "jsonv2",
    limit: "1",
    addressdetails: "1",
    "accept-language": locale,
  });
  try {
    const body = await getJson(`${NOMINATIM}/search?${params}`, 8000, signal);
    if (signal?.aborted) {
      return { status: "failed" };
    }
    const first = Array.isArray(body) ? (body[0] as Json | undefined) : undefined;
    const center = first ? toLatLng(first.lat, first.lon) : null;
    if (!first || !center) {
      return { status: "notFound" };
    }
    return { status: "found", center, label: placeName(first) ?? query };
  } catch (error) {
    if (signal?.aborted || (error instanceof DOMException && error.name === "AbortError")) {
      return { status: "failed" };
    }
    return { status: "failed" };
  }
}

export async function reverseGeocode(center: LatLng, locale: string): Promise<string | null> {
  const params = new URLSearchParams({
    lat: String(center.lat),
    lon: String(center.lng),
    format: "jsonv2",
    zoom: "10",
    "accept-language": locale,
  });
  try {
    return placeName((await getJson(`${NOMINATIM}/reverse?${params}`, 8000)) as Json);
  } catch {
    return null;
  }
}
