"use client";

import { useLocale, useTranslations } from "next-intl";
import { formatDistance, formatPaidPrice, formatWhen } from "@/lib/map-home/format";
import { KIND_GLYPHS, kindKey, type DiscoveryEvent } from "@/lib/map-home/types";
import styles from "./map-home.module.css";

export const eventCardId = (eventId: string) => `event-card-${eventId}`;

export function EventTags({ event }: { event: DiscoveryEvent }) {
  const t = useTranslations("mapHome.benefits");
  const locale = useLocale();
  const { price } = event;
  return (
    <div className={styles.tags}>
      {price.kind === "free" && <span className={styles.tag}>{t("freeEntry")}</span>}
      {price.kind === "paid" && <span className={styles.tag}>{formatPaidPrice(price, locale)}</span>}
      {event.perks.map((perk) => (
        <span key={perk} className={`${styles.tag} ${styles.tagPerk}`}>
          {t(perk)}
        </span>
      ))}
    </div>
  );
}

export function EventCard({
  event,
  selected,
  onSelect,
}: {
  event: DiscoveryEvent;
  selected: boolean;
  onSelect: (id: string) => void;
}) {
  const t = useTranslations("mapHome");
  const locale = useLocale();
  const kind = kindKey(event.kind);
  return (
    <li id={eventCardId(event.id)}>
      <article
        className={`${styles.card} ${selected ? styles.cardSelected : ""}`}
        aria-current={selected || undefined}
        onClick={() => onSelect(event.id)}
      >
        <div className={styles.kindIcon} data-kind={kind} aria-hidden="true">
          {KIND_GLYPHS[kind]}
        </div>
        <div>
          <div className={styles.meta}>
            {t(`kinds.${kind}`)} · {formatDistance(event.distanceKm, locale)}
          </div>
          <h3 className={styles.cardTitle}>{event.title}</h3>
          <div className={styles.when}>
            {formatWhen(event.startsAt, locale)}
            {event.venue && ` · ${event.venue}`}
          </div>
          <EventTags event={event} />
          <button
            type="button"
            className={styles.viewButton}
            onClick={(clickEvent) => {
              clickEvent.stopPropagation();
              onSelect(event.id);
            }}
          >
            {t("results.viewEvent")}
          </button>
        </div>
      </article>
    </li>
  );
}
