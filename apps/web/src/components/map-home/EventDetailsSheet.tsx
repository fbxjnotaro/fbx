"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState, type RefObject } from "react";
import { Link } from "@/i18n/navigation";
import { benefitsOf } from "@/lib/map-home/filters";
import { formatDateRange, formatDistance, formatPaidPrice } from "@/lib/map-home/format";
import { googleMapsDirectionsUrl } from "@/lib/map-home/google-maps";
import { kindKey, type DiscoveryEvent } from "@/lib/map-home/types";
import { EventTags } from "./EventCard";
import styles from "./map-home.module.css";

/** Non-modal so the map stays visible and interactive: drawer on desktop, bottom sheet on mobile. */
export function EventDetailsSheet({
  event,
  pricesHref,
  onClose,
  sheetRef,
}: {
  event: DiscoveryEvent;
  pricesHref: string;
  onClose: () => void;
  sheetRef: RefObject<HTMLElement | null>;
}) {
  const t = useTranslations("mapHome");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const headingRef = useRef<HTMLHeadingElement>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    headingRef.current?.focus();
    return () => previous?.focus?.();
  }, []);

  useEffect(() => {
    function onKeyDown(keyEvent: KeyboardEvent) {
      if (keyEvent.key === "Escape" && !document.querySelector("dialog[open]")) {
        onClose();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const { price, source } = event;
  const benefits = benefitsOf(event);
  const priceText =
    price.kind === "free"
      ? t("details.free")
      : price.kind === "paid"
        ? formatPaidPrice(price, locale)
        : t("details.priceUnknown");
  const sourceText =
    source.kind === "imported"
      ? [
          source.addedByAdmin && t("details.addedByAdmin"),
          t("details.sourceImported", { name: source.name }),
        ]
          .filter(Boolean)
          .join(" · ")
      : source.addedByAdmin
        ? t("details.addedByAdmin")
        : source.host
        ? `${t("details.sourceFunctionalBox")} · ${t("details.hostedBy", { host: source.host })}`
        : t("details.sourceFunctionalBox");

  return (
    <aside
      ref={sheetRef}
      className={styles.sheet}
      role="dialog"
      aria-modal="false"
      aria-labelledby={`${event.id}-title`}
    >
      <button
        type="button"
        className={styles.sheetClose}
        aria-label={t("details.close")}
        onClick={onClose}
      >
        ×
      </button>
      <div className={styles.meta}>
        {t(`kinds.${kindKey(event.kind)}`)} · {formatDistance(event.distanceKm, locale)}
        {event.isDemo && ` · ${t("details.demo")}`}
      </div>
      <h2 id={`${event.id}-title`} ref={headingRef} tabIndex={-1} className={styles.sheetTitle}>
        {event.title}
      </h2>
      {event.description && <p className={styles.sheetAbout}>{event.description}</p>}
      <EventTags event={event} />
      <dl className={styles.facts}>
        <dt>{t("details.date")}</dt>
        <dd>{formatDateRange(event.startsAt, event.endsAt, locale)}</dd>
        {event.venue && (
          <>
            <dt>{t("details.place")}</dt>
            <dd>{event.venue}</dd>
          </>
        )}
        <dt>{t("details.price")}</dt>
        <dd>{priceText}</dd>
        <dt>{t("details.benefits")}</dt>
        <dd>
          {benefits.map((benefit) => t(`benefits.${benefit}`)).join(", ")}
          {event.offerHidden ? (
            <Link href={pricesHref} className={styles.plusLink}>
              {tPlus("sentence")}
            </Link>
          ) : (
            benefits.length === 0 && t("details.noBenefits")
          )}
        </dd>
        {event.offer && (
          <>
            <dt>{t("details.offer")}</dt>
            <dd>{event.offer}</dd>
          </>
        )}
        {event.ticket && (
          <>
            <dt>{t("details.soldBy")}</dt>
            <dd>{event.ticket.sellerName}</dd>
          </>
        )}
        <dt>{t("details.source")}</dt>
        <dd>{sourceText}</dd>
      </dl>
      <div className={styles.sheetActions}>
        {event.ticket && (
          <Link href={`/tickets/${event.ticket.eventId}`} className={styles.primary}>
            {t("details.buyTicket")}
          </Link>
        )}
        {source.kind === "functionalbox" && !event.ticket && (
          <button
            type="button"
            className={styles.primary}
            onClick={() =>
              setFeedback(event.isDemo ? t("details.joinDemo") : t("details.joinUnavailable"))
            }
          >
            {t("details.join")}
          </button>
        )}
        {source.kind === "imported" && source.organizerUrl && (
          <a
            className={styles.primary}
            href={source.organizerUrl}
            target="_blank"
            rel="noopener noreferrer"
          >
            {t("details.organizerPage")}
          </a>
        )}
        <a
          className={styles.route}
          href={googleMapsDirectionsUrl(event.position)}
          target="_blank"
          rel="noopener noreferrer"
        >
          {t("details.openInMaps")}
        </a>
        <p className={styles.feedback} aria-live="polite">
          {feedback}
        </p>
      </div>
    </aside>
  );
}
