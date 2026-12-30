"use client";

import { useTranslations } from "next-intl";
import { useId } from "react";
import type { DiscoveryEvent } from "@/lib/map-home/types";
import { EventRow } from "./EventRow";
import { MapHomeDialog } from "./MapHomeDialog";
import styles from "./map-home.module.css";

/** The events of one group on the map, when they all take place at the same spot. */
export function GroupDialog({
  events,
  onSelect,
  onClose,
}: {
  events: readonly DiscoveryEvent[];
  onSelect: (id: string) => void;
  onClose: () => void;
}) {
  const t = useTranslations("mapHome");
  const titleId = useId();
  return (
    <MapHomeDialog open={events.length > 0} onClose={onClose} labelledBy={titleId}>
      <h2 id={titleId} className={styles.dialogTitle}>
        {t("results.count", { count: events.length })}
      </h2>
      <ul className={styles.eventItems}>
        {events.map((event) => (
          <EventRow key={event.id} event={event} selected={false} onSelect={onSelect} anchored={false} />
        ))}
      </ul>
      <div className={styles.dialogFooter}>
        <button type="button" className={styles.chip} onClick={onClose}>
          {t("picker.close")}
        </button>
      </div>
    </MapHomeDialog>
  );
}
