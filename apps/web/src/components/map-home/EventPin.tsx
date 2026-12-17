"use client";

import L from "leaflet";
import { Marker } from "react-leaflet";
import { KIND_GLYPHS, kindKey, type DiscoveryEvent, type KindKey } from "@/lib/map-home/types";

const icons = new Map<string, L.DivIcon>();

function pinIcon(kind: KindKey, selected: boolean): L.DivIcon {
  const key = `${kind}:${selected}`;
  let icon = icons.get(key);
  if (!icon) {
    icon = L.divIcon({
      className: "fbx-pin",
      html: `<span data-kind="${kind}" data-selected="${selected}">${KIND_GLYPHS[kind]}</span>`,
      iconSize: [40, 40],
      iconAnchor: [20, 20],
    });
    icons.set(key, icon);
  }
  return icon;
}

export function EventPin({
  event,
  selected,
  onSelect,
}: {
  event: DiscoveryEvent;
  selected: boolean;
  onSelect: (id: string) => void;
}) {
  return (
    <Marker
      position={[event.position.lat, event.position.lng]}
      icon={pinIcon(kindKey(event.kind), selected)}
      title={event.title}
      zIndexOffset={selected ? 1000 : 0}
      eventHandlers={{ click: () => onSelect(event.id) }}
    />
  );
}
