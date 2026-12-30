import { useLocale, useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { EventTags } from "@/components/map-home/EventCard";
import { Link } from "@/i18n/navigation";
import { benefitsOf } from "@/lib/map-home/filters";
import { formatDateRange, formatDistance, formatPaidPrice } from "@/lib/map-home/format";
import { googleMapsDirectionsUrl } from "@/lib/map-home/google-maps";
import { kindKey, type DiscoveryEvent } from "@/lib/map-home/types";
import styles from "./event-page.module.css";

/** Its kind, and who it comes from in words. */
export function useEventTexts(event: DiscoveryEvent) {
  const t = useTranslations("mapHome");
  const { source } = event;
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
  return { kind: kindKey(event.kind), sourceText };
}

/** One event in full: the same in the window on the map and on the page behind the link. */
export function EventDetails({
  event,
  titleId,
  heading: Heading,
  pricesHref,
  ended = false,
  showDistance = false,
  actions,
  children,
}: {
  event: DiscoveryEvent;
  titleId: string;
  heading: "h1" | "h2";
  pricesHref: string;
  ended?: boolean;
  showDistance?: boolean;
  /** Before the links to the organizer and the map. */
  actions?: ReactNode;
  /** Photos, sharing and reporting. */
  children?: ReactNode;
}) {
  const t = useTranslations("mapHome");
  const tPage = useTranslations("eventPage");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const { price, source } = event;
  const benefits = benefitsOf(event);
  const { kind, sourceText } = useEventTexts(event);
  const priceText =
    price.kind === "free"
      ? t("details.free")
      : price.kind === "paid"
        ? formatPaidPrice(price, locale)
        : t("details.priceUnknown");
  return (
    <article>
      <header className={styles.hero} data-kind={kind}>
        <p className={styles.kind}>
          {t(`kinds.${kind}`)}
          {showDistance && ` · ${formatDistance(event.distanceKm, locale)}`}
          {event.isDemo && ` · ${t("details.demo")}`}
        </p>
        <Heading id={titleId} className={styles.title}>
          {event.title}
        </Heading>
        <p className={styles.when}>{formatDateRange(event, locale)}</p>
        {event.venue && <p className={styles.where}>{event.venue}</p>}
      </header>
      <div className={styles.body}>
        {ended && <p className={styles.ended}>{tPage("ended")}</p>}
        {event.description && <p className={styles.about}>{event.description}</p>}
        <EventTags event={event} />
        <dl className={styles.facts}>
          <dt>{t("details.price")}</dt>
          <dd>{priceText}</dd>
          <dt>{t("details.benefits")}</dt>
          <dd>
            {benefits.map((benefit) => t(`benefits.${benefit}`)).join(", ")}
            {event.offerHidden ? (
              <Link href={pricesHref} className={styles.textLink}>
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
          {(event.ticket?.mode === "fbx" || event.ticket?.mode === "twint") && (
            <>
              <dt>{t("details.soldBy")}</dt>
              <dd>{event.ticket.sellerName || t("details.sourceFunctionalBox")}</dd>
            </>
          )}
          <dt>{t("details.source")}</dt>
          <dd>{sourceText}</dd>
        </dl>
        <div className={styles.actions}>
          {event.ticket && !ended && !event.ticket.shopUrl && (
            <Link href={`/tickets/${event.ticket.eventId}`} className={styles.primary}>
              {event.ticket.mode === "on_site" ? t("details.reservePlace") : t("details.buyTicket")}
            </Link>
          )}
          {event.ticket?.shopUrl && !ended && (
            <a
              className={styles.primary}
              href={event.ticket.shopUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              {t("details.ticketShop")}
            </a>
          )}
          {actions}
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
            className={styles.secondary}
            href={googleMapsDirectionsUrl(event.position)}
            target="_blank"
            rel="noopener noreferrer"
          >
            {t("details.openInMaps")}
          </a>
        </div>
        {children}
      </div>
    </article>
  );
}
