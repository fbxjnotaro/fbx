"use client";

import { useTranslations } from "next-intl";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import type { GeocodeResult, PreciseLocationResult } from "@/lib/map-home/location";
import type { PreciseStatus } from "@/lib/map-home/types";
import { MapHomeDialog } from "./MapHomeDialog";
import { RadiusControl } from "./RadiusControl";
import styles from "./map-home.module.css";

type PlaceSearch = "idle" | "searching" | "notFound" | "failed";

export function LocationPicker({
  open,
  onClose,
  radiusKm,
  onRadiusChange,
  precise,
  onLocateMe,
  onSearchPlace,
  eventCount,
}: {
  open: boolean;
  onClose: () => void;
  radiusKm: number;
  onRadiusChange: (km: number) => void;
  precise: PreciseStatus;
  onLocateMe: () => Promise<PreciseLocationResult["status"]>;
  onSearchPlace: (query: string, signal?: AbortSignal) => Promise<GeocodeResult["status"]>;
  /** Null while the events of the chosen area are loading. */
  eventCount: number | null;
}) {
  const t = useTranslations("mapHome");
  const titleId = useId();
  const placeId = useId();
  const [query, setQuery] = useState("");
  const [placeSearch, setPlaceSearch] = useState<PlaceSearch>("idle");
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (open) {
      return;
    }
    abortRef.current?.abort();
    abortRef.current = null;
    setPlaceSearch("idle");
    setQuery("");
  }, [open]);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      return;
    }
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setPlaceSearch("searching");
    const status = await onSearchPlace(trimmed, controller.signal);
    if (controller.signal.aborted) {
      return;
    }
    if (status === "found") {
      setPlaceSearch("idle");
      onClose();
    } else {
      setPlaceSearch(status);
    }
  }

  async function onPrecise() {
    if ((await onLocateMe()) === "granted") {
      onClose();
    }
  }

  const preciseFailed = precise === "denied" || precise === "unavailable";

  return (
    <MapHomeDialog open={open} onClose={onClose} labelledBy={titleId}>
      <h2 id={titleId} className={styles.dialogTitle}>
        {t("picker.title")}
      </h2>
      <form className={styles.dialogSection} onSubmit={onSubmit}>
        <label htmlFor={placeId} className={styles.dialogLabel}>
          {t("picker.placeLabel")}
        </label>
        <div className={styles.dialogRow}>
          <input
            id={placeId}
            className={styles.textInput}
            value={query}
            maxLength={80}
            autoComplete="address-level2"
            placeholder={t("picker.placePlaceholder")}
            onChange={(event) => setQuery(event.target.value)}
          />
          <button
            type="submit"
            className={`${styles.chip} ${styles.primary}`}
            disabled={placeSearch === "searching"}
          >
            {t("picker.apply")}
          </button>
        </div>
        <p
          className={`${styles.hint} ${placeSearch === "notFound" || placeSearch === "failed" ? styles.hintError : ""}`}
          aria-live="polite"
        >
          {placeSearch !== "idle" && t(`picker.${placeSearch}`)}
        </p>
      </form>
      <RadiusControl value={radiusKm} onChange={onRadiusChange} />
      <div className={styles.dialogSection}>
        <button
          type="button"
          className={styles.chip}
          disabled={precise === "requesting"}
          onClick={() => void onPrecise()}
        >
          ◎ {t("map.useMyLocation")}
        </button>
        <p className={`${styles.hint} ${preciseFailed ? styles.hintError : ""}`} aria-live="polite">
          {precise !== "idle" && t(`picker.${precise}`)}
        </p>
      </div>
      <div className={styles.dialogFooter}>
        <button type="button" className={`${styles.chip} ${styles.primary}`} onClick={onClose}>
          {eventCount === null ? t("picker.showAny") : t("picker.show", { count: eventCount })}
        </button>
      </div>
    </MapHomeDialog>
  );
}
