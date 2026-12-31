"use client";

import { useLocale, useTranslations } from "next-intl";
import { formatDistance, formatPaidPrice, formatTime, shortPlace } from "@/lib/map-home/format";
import { kindKey, type DiscoveryEvent, type KindKey } from "@/lib/map-home/types";
import { eventCardId } from "./event-card-id";
import styles from "./map-home.module.css";

/** A calendar leaf, coloured by the kind of event. */
export function DateLeaf({
  date,
  timeZone,
  kind,
}: {
  date: Date;
  timeZone: string;
  kind?: KindKey;
}) {
  const locale = useLocale();
  const part = (options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(locale, { ...options, timeZone }).format(date).replace(/\.$/, "");
  return (
    <span className={styles.leaf} data-kind={kind}>
      <span>{part({ weekday: "short" })}</span>
      <b>{new Intl.DateTimeFormat("en", { day: "numeric", timeZone }).format(date)}</b>
      <span>{part({ month: "short" })}</span>
    </span>
  );
}

/** One event in the list: the whole row opens it. */
export function EventRow({
  event,
  selected,
  onSelect,
  onHover,
  anchored = true,
}: {
  event: DiscoveryEvent;
  selected: boolean;
  onSelect: (id: string) => void;
  /** The mouse is over the row, or has left it. */
  onHover?: (id: string | null) => void;
  /** Whether the map scrolls to this row. Off where the same event is also in the list. */
  anchored?: boolean;
}) {
  const t = useTranslations("mapHome");
  const locale = useLocale();
  const kind = kindKey(event.kind);
  const { price } = event;
  return (
    <li id={anchored ? eventCardId(event.id) : undefined}>
      <button
        type="button"
        className={styles.row}
        aria-current={selected || undefined}
        onClick={() => onSelect(event.id)}
        onPointerEnter={({ pointerType }) => pointerType === "mouse" && onHover?.(event.id)}
        onPointerLeave={() => onHover?.(null)}
      >
        <DateLeaf date={event.startsAt} timeZone={event.timeZone} kind={kind} />
        <span className={styles.rowText}>
          <span className={styles.rowTitle}>{event.title}</span>
          <span className={styles.rowMeta}>
            <span className="sr-only">{t(`kinds.${kind}`)}, </span>
            {[formatTime(event, locale), formatDistance(event.distanceKm, locale), shortPlace(event.venue)]
              .filter(Boolean)
              .join(" · ")}
          </span>
          {event.perks.length > 0 && (
            <span className={styles.tags}>
              {event.perks.map((perk) => (
                <span key={perk} className={`${styles.tag} ${styles.tagPerk}`}>
                  {t(`benefits.${perk}`)}
                </span>
              ))}
            </span>
          )}
        </span>
        {price.kind !== "unknown" && (
          <span className={styles.rowPrice}>
            {price.kind === "free" ? t("details.free") : formatPaidPrice(price, locale)}
          </span>
        )}
      </button>
    </li>
  );
}
