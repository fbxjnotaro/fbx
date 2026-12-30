"use client";

import { useTranslations } from "next-intl";
import { useEffect, type ReactNode } from "react";
import { useSheetDrag } from "@/hooks/use-sheet-drag";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import type { EventsStatus } from "@/lib/map-home/use-discovery-events";
import {
  widerRadius,
  type DiscoveryEvent,
  type PreciseStatus,
  type SortMode,
} from "@/lib/map-home/types";
import { EventCard } from "./EventCard";
import { eventCardId } from "./event-card-id";
import { EventRow } from "./EventRow";
import styles from "./map-home.module.css";

const SORT_MODES: SortMode[] = ["recommended", "distance", "date"];

export function EventList({
  locating,
  status,
  events,
  totalInArea,
  isDemo,
  selectedId,
  onSelect,
  sort,
  onSortChange,
  radiusKm,
  showLocationNotice,
  precise,
  interests,
  plusNotice,
  expanded,
  onExpandedChange,
  few,
  onRetry,
  onClearFilters,
  onWiden,
  onChooseArea,
  onShowAllEvents,
  onUseInterests,
}: {
  locating: boolean;
  status: EventsStatus;
  events: readonly DiscoveryEvent[];
  totalInArea: number;
  isDemo: boolean;
  selectedId: string | null;
  onSelect: (id: string) => void;
  sort: SortMode;
  onSortChange: (sort: SortMode) => void;
  radiusKm: number;
  showLocationNotice: boolean;
  precise: PreciseStatus;
  /** Whether saved interests narrow the search, or are paused for this visit. */
  interests: "none" | "filtering" | "paused";
  plusNotice: ReactNode;
  expanded: boolean;
  onExpandedChange: (expanded: boolean) => void;
  /** The area has events, but so few that a wider search is worth offering. */
  few: boolean;
  onRetry: () => void;
  onClearFilters: () => void;
  onWiden: (km: number) => void;
  onChooseArea: () => void;
  onShowAllEvents: () => void;
  onUseInterests: () => void;
}) {
  const t = useTranslations("mapHome");
  const touch = useTouchLayout();
  const drag = useSheetDrag({ expanded, scrollerClass: styles.resultsBody!, onExpandedChange });
  const wider = widerRadius(radiusKm);
  const Item = touch ? EventRow : EventCard;

  useEffect(() => {
    if (selectedId) {
      document.getElementById(eventCardId(selectedId))?.scrollIntoView({ block: "nearest" });
    }
  }, [selectedId]);

  const showSkeleton = status === "loading" && totalInArea === 0;
  const count = locating
    ? t("location.finding")
    : status === "loading"
      ? showSkeleton
        ? t("results.loading")
        : t("results.updating")
      : status === "ready"
        ? t("results.count", { count: events.length })
        : "";

  return (
    <aside
      className={`${styles.results} ${expanded ? styles.resultsExpanded : ""}`}
      aria-label={t("results.label")}
      {...drag}
    >
      <button
        type="button"
        className={styles.handle}
        aria-label={expanded ? t("results.collapse") : t("results.expand")}
        aria-expanded={expanded}
        onClick={() => onExpandedChange(!expanded)}
      />
      <div className={styles.resultsHead}>
        <div>
          <h2 className={styles.resultsTitle} aria-live={touch ? "polite" : undefined}>
            {!touch
              ? t("results.title")
              : status === "ready" && !locating
                ? t("results.nearby", { count: events.length })
                : count || t("results.title")}
          </h2>
          {!touch && (
            <div className={styles.count} aria-live="polite">
              {count}
            </div>
          )}
        </div>
        <select
          className={styles.sort}
          aria-label={t("results.sortLabel")}
          value={sort}
          onChange={(event) => onSortChange(event.target.value as SortMode)}
        >
          {SORT_MODES.map((mode) => (
            <option key={mode} value={mode}>
              {t(`results.sort.${mode}`)}
            </option>
          ))}
        </select>
      </div>

      <div className={styles.resultsBody}>
        {few && wider !== null && (
          <div className={styles.notice} role="status">
            {t("results.few", { km: radiusKm })}
            <div>
              <button
                type="button"
                className={`${styles.chip} ${styles.primary}`}
                onClick={() => onWiden(wider)}
              >
                {t("states.widen", { km: wider })}
              </button>
            </div>
          </div>
        )}

        {showLocationNotice && (precise === "denied" || precise === "unavailable") && (
          <div className={styles.notice} role="status">
            {t(`states.${precise}`)}
            <div>
              <button type="button" className={styles.chip} onClick={onChooseArea}>
                {t("states.chooseArea")}
              </button>
            </div>
          </div>
        )}

        {plusNotice}

        {interests === "paused" && (
          <div className={styles.notice} role="status">
            {t("states.interestsPaused")}
            <div>
              <button type="button" className={styles.chip} onClick={onUseInterests}>
                {t("states.useInterests")}
              </button>
            </div>
          </div>
        )}

        {isDemo && totalInArea > 0 && <p className={styles.demoNote}>{t("results.demoNote")}</p>}

        {status === "error" ? (
          <div className={styles.state} role="alert">
            <p>{t("states.error")}</p>
            <button type="button" className={`${styles.chip} ${styles.primary}`} onClick={onRetry}>
              {t("states.retry")}
            </button>
          </div>
        ) : showSkeleton ? (
          <div aria-hidden="true">
            <div className={styles.skeleton} />
            <div className={styles.skeleton} />
            <div className={styles.skeleton} />
          </div>
        ) : totalInArea === 0 && interests === "filtering" ? (
          <div className={styles.state}>
            <p>{t("states.emptyInterests", { km: radiusKm })}</p>
            <div className={styles.promptActions}>
              <button
                type="button"
                className={`${styles.chip} ${styles.primary}`}
                onClick={onShowAllEvents}
              >
                {t("states.showAll")}
              </button>
              <button type="button" className={styles.chip} onClick={onChooseArea}>
                {t("states.changeArea")}
              </button>
            </div>
          </div>
        ) : totalInArea === 0 ? (
          <div className={styles.state}>
            <p>{t("states.emptyArea", { km: radiusKm })}</p>
            <div className={styles.promptActions}>
              {wider !== null && (
                <button
                  type="button"
                  className={`${styles.chip} ${styles.primary}`}
                  onClick={() => onWiden(wider)}
                >
                  {t("states.widen", { km: wider })}
                </button>
              )}
              <button type="button" className={styles.chip} onClick={onChooseArea}>
                {t("states.changeArea")}
              </button>
            </div>
          </div>
        ) : events.length === 0 ? (
          <div className={styles.state}>
            <p>{t("states.emptyFiltered")}</p>
            <button type="button" className={styles.chip} onClick={onClearFilters}>
              {t("states.clearFilters")}
            </button>
          </div>
        ) : (
          <ul className={styles.eventItems}>
            {events.map((event) => (
              <Item
                key={event.id}
                event={event}
                selected={event.id === selectedId}
                onSelect={onSelect}
              />
            ))}
          </ul>
        )}
      </div>
    </aside>
  );
}
