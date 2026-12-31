"use client";

import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { useEffect } from "react";
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from "react-leaflet";
import type { LatLng } from "@/lib/map-home/types";
import styles from "./events.module.css";

const icon = L.divIcon({ className: styles.pin, iconSize: [24, 24], iconAnchor: [12, 12] });

/** The pin of one event: drag it, or click where it belongs. */
export default function PinMap({
  position,
  label,
  onMove,
}: {
  position: LatLng;
  label: string;
  onMove: (lat: number, lng: number) => void;
}) {
  return (
    <MapContainer
      className={styles.pinMap}
      center={[position.lat, position.lng]}
      zoom={16}
      scrollWheelZoom={false}
    >
      <TileLayer
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        maxZoom={19}
      />
      <Marker
        position={[position.lat, position.lng]}
        icon={icon}
        title={label}
        draggable
        eventHandlers={{
          dragend: (event) => {
            const at = (event.target as L.Marker).getLatLng().wrap();
            onMove(at.lat, at.lng);
          },
        }}
      />
      <Follow position={position} onMove={onMove} />
    </MapContainer>
  );
}

function Follow({ position, onMove }: { position: LatLng; onMove: (lat: number, lng: number) => void }) {
  const map = useMap();
  useMapEvents({
    click: (event) => {
      const at = event.latlng.wrap();
      onMove(at.lat, at.lng);
    },
  });
  useEffect(() => {
    map.panInside([position.lat, position.lng], { padding: [32, 32] });
  }, [map, position.lat, position.lng]);
  return null;
}
