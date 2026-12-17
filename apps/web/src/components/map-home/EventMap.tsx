"use client";

import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { useTranslations } from "next-intl";
import { useEffect, useRef, type RefObject } from "react";
import {
  AttributionControl,
  Circle,
  MapContainer,
  Marker,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import { DEFAULT_AREA } from "@/lib/map-home/location";
import type { DiscoveryEvent, LatLng, SearchArea } from "@/lib/map-home/types";
import { EventPin } from "./EventPin";
import styles from "./map-home.module.css";

export type EventMapProps = {
  area: SearchArea | null;
  radiusKm: number;
  events: readonly DiscoveryEvent[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  /** User-driven map center, or null when a programmatic fit recenters the search area. */
  onViewChange: (center: LatLng | null) => void;
  onLocateMe: () => void;
  locating: boolean;
  /** Bumping this re-fits the map to the search circle. */
  fitRequest: number;
  /** The open details sheet; the map keeps the selected pin clear of it. */
  sheetRef: RefObject<HTMLElement | null>;
};

type PendingFit = { lat: number; lng: number; radiusKm: number };
type MapWithViewGate = L.Map & { _fbxSkipViewReports?: number };

/**
 * Ignore moveend from programmatic map changes. Clears even when Leaflet skips
 * moveend (no-op panInside / fitBounds), so a leftover skip cannot swallow a user pan.
 */
function runProgrammaticMove(map: L.Map, action: () => void) {
  const gated = map as MapWithViewGate;
  gated._fbxSkipViewReports = (gated._fbxSkipViewReports ?? 0) + 1;
  let settled = false;
  const settle = () => {
    if (settled) {
      return;
    }
    settled = true;
    gated._fbxSkipViewReports = Math.max(0, (gated._fbxSkipViewReports ?? 1) - 1);
    map.off("moveend", settle);
  };
  map.once("moveend", settle);
  action();
  window.setTimeout(settle, 100);
}

const userDotIcon = L.divIcon({ className: "fbx-user-dot", iconSize: [20, 20] });

export default function EventMap({
  area,
  radiusKm,
  events,
  selectedId,
  onSelect,
  onViewChange,
  onLocateMe,
  locating,
  fitRequest,
  sheetRef,
}: EventMapProps) {
  const initial = area?.center ?? DEFAULT_AREA.center;
  const pendingFitRef = useRef<PendingFit | null>(null);
  return (
    <MapContainer
      className={styles.mapCanvas}
      center={[initial.lat, initial.lng]}
      zoom={12}
      zoomControl={false}
      attributionControl={false}
    >
      <TileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        maxZoom={19}
      />
      <AttributionControl position="bottomleft" />
      {area && (
        <Circle
          center={[area.center.lat, area.center.lng]}
          radius={radiusKm * 1000}
          interactive={false}
          pathOptions={{
            color: "#ff603e",
            weight: 1.5,
            fillColor: "#ff603e",
            fillOpacity: 0.05,
            dashArray: area.mode === "approximate" ? "6 6" : undefined,
          }}
        />
      )}
      {area?.mode === "precise" && (
        <Marker
          position={[area.center.lat, area.center.lng]}
          icon={userDotIcon}
          interactive={false}
          keyboard={false}
        />
      )}
      {events.map((event) => (
        <EventPin
          key={event.id}
          event={event}
          selected={event.id === selectedId}
          onSelect={onSelect}
        />
      ))}
      <FitToArea
        area={area}
        radiusKm={radiusKm}
        fitRequest={fitRequest}
        pendingFitRef={pendingFitRef}
        onViewChange={onViewChange}
      />
      <FollowSelection events={events} selectedId={selectedId} sheetRef={sheetRef} />
      <ViewWatcher onViewChange={onViewChange} />
      <ResizeSync pendingFitRef={pendingFitRef} onViewChange={onViewChange} />
      <MapControls onLocateMe={onLocateMe} locating={locating} />
    </MapContainer>
  );
}

function fitMapToCircle(
  map: L.Map,
  target: PendingFit,
  onViewChange: (center: LatLng | null) => void,
) {
  runProgrammaticMove(map, () => {
    map.fitBounds(L.latLng(target.lat, target.lng).toBounds(target.radiusKm * 2000), {
      padding: [24, 24],
    });
  });
  onViewChange(null);
}

function FitToArea({
  area,
  radiusKm,
  fitRequest,
  pendingFitRef,
  onViewChange,
}: {
  area: SearchArea | null;
  radiusKm: number;
  fitRequest: number;
  pendingFitRef: RefObject<PendingFit | null>;
  onViewChange: (center: LatLng | null) => void;
}) {
  const map = useMap();
  const lat = area?.center.lat;
  const lng = area?.center.lng;
  useEffect(() => {
    if (lat === undefined || lng === undefined) {
      pendingFitRef.current = null;
      return;
    }
    const target = { lat, lng, radiusKm };
    const rect = map.getContainer().getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) {
      // Mobile list view hides the map; fit once it is visible again.
      pendingFitRef.current = target;
      return;
    }
    pendingFitRef.current = null;
    fitMapToCircle(map, target, onViewChange);
  }, [map, lat, lng, radiusKm, fitRequest, pendingFitRef, onViewChange]);
  return null;
}

function FollowSelection({
  events,
  selectedId,
  sheetRef,
}: {
  events: readonly DiscoveryEvent[];
  selectedId: string | null;
  sheetRef: RefObject<HTMLElement | null>;
}) {
  const map = useMap();
  const target = events.find((event) => event.id === selectedId)?.position;
  const lat = target?.lat;
  const lng = target?.lng;
  useEffect(() => {
    if (lat === undefined || lng === undefined) {
      return;
    }
    const mapRect = map.getContainer().getBoundingClientRect();
    const sheetRect = sheetRef.current?.getBoundingClientRect();
    let right = 0;
    let bottom = 0;
    if (sheetRect && sheetRect.top <= mapRect.top + 1) {
      right = Math.max(0, mapRect.right - sheetRect.left);
    } else if (sheetRect) {
      bottom = Math.max(0, mapRect.bottom - sheetRect.top);
    }
    const marginX = Math.min(48, Math.max(0, mapRect.width - right) / 3);
    const marginY = Math.min(48, Math.max(0, mapRect.height - bottom) / 3);
    runProgrammaticMove(map, () => {
      map.panInside([lat, lng], {
        paddingTopLeft: [marginX, marginY],
        paddingBottomRight: [right + marginX, bottom + marginY],
      });
    });
  }, [map, lat, lng, sheetRef]);
  return null;
}

/** User pans, zooms, and keyboard moves — not programmatic fitBounds / panInside / resize. */
function ViewWatcher({ onViewChange }: { onViewChange: (center: LatLng | null) => void }) {
  useMapEvents({
    moveend: (event) => {
      const map = event.target as MapWithViewGate;
      if (map._fbxSkipViewReports) {
        return;
      }
      const center = map.getCenter();
      onViewChange({ lat: center.lat, lng: center.lng });
    },
  });
  return null;
}

function ResizeSync({
  pendingFitRef,
  onViewChange,
}: {
  pendingFitRef: RefObject<PendingFit | null>;
  onViewChange: (center: LatLng | null) => void;
}) {
  const map = useMap();
  useEffect(() => {
    const observer = new ResizeObserver(() => {
      const pending = pendingFitRef.current;
      const rect = map.getContainer().getBoundingClientRect();
      runProgrammaticMove(map, () => {
        map.invalidateSize();
      });
      if (!pending || rect.width === 0 || rect.height === 0) {
        return;
      }
      pendingFitRef.current = null;
      fitMapToCircle(map, pending, onViewChange);
    });
    observer.observe(map.getContainer());
    return () => observer.disconnect();
  }, [map, pendingFitRef, onViewChange]);
  return null;
}

function MapControls({ onLocateMe, locating }: { onLocateMe: () => void; locating: boolean }) {
  const map = useMap();
  const t = useTranslations("mapHome.map");
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (ref.current) {
      L.DomEvent.disableClickPropagation(ref.current);
      L.DomEvent.disableScrollPropagation(ref.current);
    }
  }, []);

  return (
    <div ref={ref} className={styles.mapControls}>
      <button type="button" aria-label={t("zoomIn")} title={t("zoomIn")} onClick={() => map.zoomIn()}>
        +
      </button>
      <button type="button" aria-label={t("zoomOut")} title={t("zoomOut")} onClick={() => map.zoomOut()}>
        −
      </button>
      <button
        type="button"
        aria-label={locating ? t("locating") : t("useMyLocation")}
        title={t("useMyLocation")}
        disabled={locating}
        onClick={onLocateMe}
      >
        ◎
      </button>
    </div>
  );
}
