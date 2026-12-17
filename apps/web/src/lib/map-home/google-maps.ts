import type { LatLng } from "./types";

export function googleMapsDirectionsUrl(position: LatLng): string {
  const destination = `${position.lat},${position.lng}`;
  return `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(destination)}`;
}
