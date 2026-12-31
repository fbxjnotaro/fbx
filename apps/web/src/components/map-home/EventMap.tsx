"use client";

import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { useTranslations } from "next-intl";
import { useEffect, useEffectEvent, useRef, useState, type RefObject } from "react";
import {
  AttributionControl,
  Circle,
  MapContainer,
  Marker,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import { Icon, iconMarkup } from "@/components/Icon";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import { DEFAULT_AREA } from "@/lib/map-home/location";
import { kindKey, type DiscoveryEvent, type KindKey, type LatLng, type SearchArea } from "@/lib/map-home/types";
import styles from "./map-home.module.css";

export type EventMapProps = {
  area: SearchArea | null;
  radiusKm: number;
  events: readonly DiscoveryEvent[];
  selectedId: string | null;
  /** The event under the mouse in the list. */
  hoveredId: string | null;
  onSelect: (id: string) => void;
  /** Tapping a group that no zoom can separate. */
  onSelectGroup: (ids: string[]) => void;
  /** User-driven map center, or null when a programmatic fit recenters the search area. */
  onViewChange: (center: LatLng | null) => void;
  onLocateMe: () => void;
  locating: boolean;
  /** Bumping this re-fits the map to the search circle. */
  fitRequest: number;
  /** How much of the map the list covers on a phone. A change fits the map again. */
  coveredPx: number;
};

type PendingFit = { lat: number; lng: number; radiusKm: number };
type MapWithViewGate = L.Map & { _fbxSkipViewReports?: number };

/**
 * Ignore moveend from programmatic map changes. Clears even when Leaflet skips
 * moveend (no-op panInside / fitBounds), so a leftover skip cannot swallow a user pan.
 */
function runProgrammaticMove(map: L.Map, action: () => void, longestMs = 100) {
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
  window.setTimeout(settle, longestMs);
}

/** The part of the map that nothing covers, from the style sheet: `--map-*` in pixels. */
function mapInsets(map: L.Map) {
  const style = getComputedStyle(map.getContainer());
  const read = (name: string) => Number.parseFloat(style.getPropertyValue(name)) || 24;
  const side = read("--map-side");
  // On a computer an open event lies over the left of the map.
  const left = Number.parseFloat(style.getPropertyValue("--map-left")) || side;
  return { side, left, top: read("--map-top"), bottom: read("--map-bottom") };
}

function visibleCenter(map: L.Map): L.LatLng {
  const { side, left, top, bottom } = mapInsets(map);
  const { x, y } = map.getSize();
  return map.containerPointToLatLng([(left + x - side) / 2, (top + y - bottom) / 2]);
}

const userDotIcon = L.divIcon({ className: "fbx-user-dot", iconSize: [20, 20] });

export default function EventMap({
  area,
  radiusKm,
  events,
  selectedId,
  hoveredId,
  onSelect,
  onSelectGroup,
  onViewChange,
  onLocateMe,
  locating,
  fitRequest,
  coveredPx,
}: EventMapProps) {
  const touch = useTouchLayout();
  const initial = area?.center ?? DEFAULT_AREA.center;
  const pendingFitRef = useRef<PendingFit | null>(null);
  return (
    <MapContainer
      className={styles.mapCanvas}
      center={[initial.lat, initial.lng]}
      zoom={12}
      // Half steps make the circle fill the space.
      zoomSnap={0.5}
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
            dashArray: area.mode === "default" ? "6 6" : undefined,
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
      <GroupedPins
        events={events}
        activeId={hoveredId ?? selectedId}
        onSelect={onSelect}
        onSelectGroup={onSelectGroup}
      />
      <FitToArea
        area={area}
        radiusKm={radiusKm}
        fitRequest={fitRequest}
        coveredPx={coveredPx}
        pendingFitRef={pendingFitRef}
        onViewChange={onViewChange}
      />
      <FollowSelection
        events={events}
        selectedId={selectedId}
        zoomsIn={!touch}
        overview={area ? `${area.center.lat},${area.center.lng},${radiusKm},${fitRequest}` : ""}
      />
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
  const { side, left, top, bottom } = mapInsets(map);
  runProgrammaticMove(map, () => {
    map.fitBounds(L.latLng(target.lat, target.lng).toBounds(target.radiusKm * 2000), {
      paddingTopLeft: [left, top],
      paddingBottomRight: [side, bottom],
    });
  });
  onViewChange(null);
}

function FitToArea({
  area,
  radiusKm,
  fitRequest,
  coveredPx,
  pendingFitRef,
  onViewChange,
}: {
  area: SearchArea | null;
  radiusKm: number;
  fitRequest: number;
  coveredPx: number;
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
  }, [map, lat, lng, radiusKm, fitRequest, coveredPx, pendingFitRef, onViewChange]);
  return null;
}

/** Closer than this on the screen, two pins cover each other. */
const GROUP_PX = 44;
const MAX_GROUP_ZOOM = 18;

type Group = { x: number; y: number; events: DiscoveryEvent[] };

function groupEvents(map: L.Map, events: readonly DiscoveryEvent[], zoom: number): Group[] {
  const groups: Group[] = [];
  for (const event of events) {
    const { x, y } = map.project([event.position.lat, event.position.lng], zoom);
    const near = groups.find((group) => Math.hypot(group.x - x, group.y - y) < GROUP_PX);
    if (near) {
      near.events.push(event);
    } else {
      groups.push({ x, y, events: [event] });
    }
  }
  return groups;
}

const groupIcon = (count: number, active: boolean) =>
  L.divIcon({
    className: "fbx-pin",
    html: `<span class="fbx-group" data-active="${active}">${count}</span>`,
    iconSize: [46, 46],
    iconAnchor: [23, 23],
  });

const pinIcons = new Map<string, L.DivIcon>();

function pinIcon(kind: KindKey, active: boolean): L.DivIcon {
  const key = `${kind}:${active}`;
  let icon = pinIcons.get(key);
  if (!icon) {
    icon = L.divIcon({
      className: "fbx-pin",
      html: `<span class="fbx-drop" data-kind="${kind}" data-active="${active}">${iconMarkup(kind)}</span>`,
      iconSize: [44, 48],
      iconAnchor: [22, 46],
    });
    pinIcons.set(key, icon);
  }
  return icon;
}

/** Events that would cover each other become one number. */
function GroupedPins({
  events,
  activeId,
  onSelect,
  onSelectGroup,
}: {
  events: readonly DiscoveryEvent[];
  /** Under the mouse in the list, or open: its pin stands out. */
  activeId: string | null;
  onSelect: (id: string) => void;
  onSelectGroup: (ids: string[]) => void;
}) {
  const map = useMap();
  const t = useTranslations("mapHome");
  const [zoom, setZoom] = useState(() => map.getZoom());
  useMapEvents({ zoomend: () => setZoom(map.getZoom()) });

  function open(group: Group) {
    if (groupEvents(map, group.events, MAX_GROUP_ZOOM).length === 1) {
      onSelectGroup(group.events.map((event) => event.id));
      return;
    }
    const { side, left, top, bottom } = mapInsets(map);
    map.fitBounds(
      L.latLngBounds(group.events.map(({ position }) => [position.lat, position.lng])),
      {
        paddingTopLeft: [left + 30, top + 30],
        paddingBottomRight: [side + 30, bottom + 30],
        maxZoom: MAX_GROUP_ZOOM,
      },
    );
  }

  return groupEvents(map, events, zoom).map((group) => {
    const [first] = group.events;
    if (!first) {
      return null;
    }
    const alone = group.events.length === 1;
    const active = group.events.some((event) => event.id === activeId);
    return (
      <Marker
        key={`${first.id}:${group.events.length}`}
        position={[first.position.lat, first.position.lng]}
        icon={
          alone ? pinIcon(kindKey(first.kind), active) : groupIcon(group.events.length, active)
        }
        zIndexOffset={active ? 1000 : 0}
        title={alone ? first.title : t("results.count", { count: group.events.length })}
        eventHandlers={{ click: () => (alone ? onSelect(first.id) : open(group)) }}
      />
    );
  });
}

/** The first zoom, from the present one on, at which the event has a pin of its own. */
function zoomApart(map: L.Map, events: readonly DiscoveryEvent[], id: string): number {
  const now = map.getZoom();
  for (let zoom = now; zoom <= MAX_GROUP_ZOOM; zoom += 0.5) {
    const group = groupEvents(map, events, zoom).find((g) => g.events.some((e) => e.id === id));
    if (group?.events.length === 1) {
      return zoom;
    }
  }
  return now;
}

/** Keeps the open event in sight. */
function FollowSelection({
  events,
  selectedId,
  zoomsIn,
  overview,
}: {
  events: readonly DiscoveryEvent[];
  selectedId: string | null;
  /** Whether the map comes closer when the event is one of a group, and goes back afterwards. */
  zoomsIn: boolean;
  /** What the whole map shows. When it changes there is no earlier view to go back to. */
  overview: string;
}) {
  const map = useMap();
  const before = useRef<{ center: L.LatLng; zoom: number } | null>(null);
  const target = events.find((event) => event.id === selectedId)?.position;
  const lat = target?.lat;
  const lng = target?.lng;

  // Who moves the map by hand stays where they are.
  useMapEvents({
    dragstart: () => {
      before.current = null;
    },
    zoomstart: () => {
      if (!(map as MapWithViewGate)._fbxSkipViewReports) {
        before.current = null;
      }
    },
  });

  useEffect(() => {
    before.current = null;
  }, [overview]);

  const show = useEffectEvent((position: LatLng, id: string) => {
    const { side, left, top, bottom } = mapInsets(map);
    const zoom = zoomsIn ? zoomApart(map, events, id) : map.getZoom();
    if (zoom > map.getZoom()) {
      before.current ??= { center: map.getCenter(), zoom: map.getZoom() };
      const middle = map
        .project([position.lat, position.lng], zoom)
        .subtract([(left - side) / 2, (top - bottom) / 2]);
      runProgrammaticMove(map, () => map.setView(map.unproject(middle, zoom), zoom), 500);
      return;
    }
    runProgrammaticMove(map, () => {
      map.panInside([position.lat, position.lng], {
        paddingTopLeft: [Math.max(48, left + 24), top + 24],
        paddingBottomRight: [48, bottom + 24],
      });
    });
  });

  useEffect(() => {
    if (selectedId !== null && lat !== undefined && lng !== undefined) {
      show({ lat, lng }, selectedId);
      return;
    }
    const view = before.current;
    before.current = null;
    if (view) {
      runProgrammaticMove(map, () => map.setView(view.center, view.zoom), 500);
    }
  }, [map, selectedId, lat, lng]);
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
      const center = visibleCenter(map);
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
      <button type="button" className={styles.zoomButton} aria-label={t("zoomIn")} title={t("zoomIn")} onClick={() => map.zoomIn()}>
        +
      </button>
      <button type="button" className={styles.zoomButton} aria-label={t("zoomOut")} title={t("zoomOut")} onClick={() => map.zoomOut()}>
        −
      </button>
      <button
        type="button"
        aria-label={locating ? t("locating") : t("useMyLocation")}
        title={t("useMyLocation")}
        disabled={locating}
        onClick={onLocateMe}
      >
        <Icon name="locate" />
      </button>
    </div>
  );
}
