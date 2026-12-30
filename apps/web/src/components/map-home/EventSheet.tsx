"use client";

import { useLocale, useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { useEventTexts } from "@/components/event-page/EventDetails";
import { useShareEvent } from "@/components/event-page/ShareEvent";
import page from "@/components/event-page/event-page.module.css";
import { Icon, type IconName } from "@/components/Icon";
import { Link } from "@/i18n/navigation";
import { formatDateRange, formatDistance, formatPaidPrice } from "@/lib/map-home/format";
import { googleMapsDirectionsUrl } from "@/lib/map-home/google-maps";
import type { DiscoveryEvent } from "@/lib/map-home/types";
import { EventTags } from "./EventCard";
import styles from "./event-sheet.module.css";

/** One event on phones and tablets: back on top, the action always in reach at the bottom. */
export function EventSheet({
  event,
  titleId,
  pricesHref,
  onClose,
  children,
}: {
  event: DiscoveryEvent;
  titleId: string;
  pricesHref: string;
  onClose: () => void;
  /** Photos, sharing and reporting. */
  children: ReactNode;
}) {
  const t = useTranslations("mapHome");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const { kind, sourceText } = useEventTexts(event);
  const { ticket, source, price } = event;

  return (
    <article className={styles.sheet}>
      <div className={styles.scroll}>
        <header className={`${page.hero} ${styles.hero}`} data-kind={kind}>
          <div className={styles.top}>
            <button type="button" aria-label={t("details.close")} onClick={onClose}>
              <Icon name="back" />
            </button>
            {event.pageId && <ShareButton pageId={event.pageId} title={event.title} />}
          </div>
          <p className={styles.kind}>
            {t(`kinds.${kind}`)} · {formatDistance(event.distanceKm, locale)}
            {event.isDemo && ` · ${t("details.demo")}`}
          </p>
          <h2 id={titleId} className={styles.title}>
            {event.title}
          </h2>
        </header>
        <div className={styles.body}>
          <Fact icon="date">
            <b>{formatDateRange(event, locale)}</b>
          </Fact>
          <Fact
            icon="place"
            action={
              <a
                href={googleMapsDirectionsUrl(event.position)}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={`${t("details.route")}: ${t("details.openInMaps")}`}
              >
                {t("details.route")}
              </a>
            }
          >
            <b>{event.venue || formatDistance(event.distanceKm, locale)}</b>
          </Fact>
          <Fact icon="store">
            {ticket?.sellerName ? (
              <>
                <b>{ticket.sellerName}</b>
                <span>
                  {source.kind === "imported" || source.addedByAdmin
                    ? sourceText
                    : t("details.organizer")}
                </span>
              </>
            ) : (
              <span>{sourceText}</span>
            )}
          </Fact>
          {event.offer && (
            <Fact icon="gift">
              <b>{event.offer}</b>
              <span>{t("details.offer")}</span>
            </Fact>
          )}
          {event.offerHidden && (
            <Fact icon="gift">
              <Link href={pricesHref} className={page.textLink}>
                {tPlus("sentence")}
              </Link>
            </Fact>
          )}
          {event.perks.length > 0 && <EventTags event={event} />}
          {event.description && <p className={styles.about}>{event.description}</p>}
          <div className={`${page.body} ${styles.extras}`}>
            {source.kind === "imported" && source.organizerUrl && ticket && (
              <a
                className={page.secondary}
                href={source.organizerUrl}
                target="_blank"
                rel="noopener noreferrer"
              >
                {t("details.organizerPage")}
              </a>
            )}
            {children}
          </div>
        </div>
      </div>
      <footer className={styles.footer}>
        <p className={styles.price}>
          <b>
            {price.kind === "free"
              ? t("details.free")
              : price.kind === "paid"
                ? formatPaidPrice(price, locale)
                : "–"}
          </b>
          <span>
            {price.kind === "unknown"
              ? t("details.priceUnknown")
              : price.kind === "paid" && ticket && t("details.perPerson")}
          </span>
        </p>
        <SheetAction event={event} />
      </footer>
    </article>
  );
}

function Fact({
  icon,
  action,
  children,
}: {
  icon: IconName;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className={styles.fact}>
      <span className={styles.factIcon}>
        <Icon name={icon} />
      </span>
      <div>{children}</div>
      {action}
    </div>
  );
}

/** What there is to do: buy or reserve, the organizer's page, else the way there. */
function SheetAction({ event }: { event: DiscoveryEvent }) {
  const t = useTranslations("mapHome.details");
  const { ticket, source } = event;
  if (ticket && !ticket.shopUrl) {
    return (
      <Link href={`/tickets/${ticket.eventId}`} className={styles.action}>
        {ticket.mode === "on_site" ? t("reservePlace") : t("buyTicket")}
      </Link>
    );
  }
  const [href, label] = ticket?.shopUrl
    ? [ticket.shopUrl, t("ticketShop")]
    : source.kind === "imported" && source.organizerUrl
      ? [source.organizerUrl, t("organizerPage")]
      : [googleMapsDirectionsUrl(event.position), t("openInMaps")];
  return (
    <a href={href} className={styles.action} target="_blank" rel="noopener noreferrer">
      {label}
    </a>
  );
}

function ShareButton({ pageId, title }: { pageId: string; title: string }) {
  const t = useTranslations("eventPage.share");
  const { share, result, link } = useShareEvent(pageId, title);
  return (
    <div className={styles.shareTop}>
      {result && (
        <span role="status">
          {result === "copied" ? t("copied") : t("failed", { link: link() })}
        </span>
      )}
      <button
        type="button"
        aria-label={t("share")}
        onClick={() => void share()}
      >
        <Icon name="share" />
      </button>
    </div>
  );
}
