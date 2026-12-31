"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { useBackCloses } from "@/hooks/use-back-closes";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import { EventDetails } from "@/components/event-page/EventDetails";
import styles from "@/components/event-page/event-page.module.css";
import { EventPhotos } from "@/components/event-page/EventPhotos";
import { HiddenPhotos } from "@/components/event-page/HiddenPhotos";
import { ReportEvent } from "@/components/event-page/ReportEvent";
import { ShareEvent } from "@/components/event-page/ShareEvent";
import { Link } from "@/i18n/navigation";
import { eventPath, getEventPage, type EventPage } from "@/lib/event-page/api";
import type { DiscoveryEvent } from "@/lib/map-home/types";
import { EventSheet } from "./EventSheet";
import { MapHomeDialog } from "./MapHomeDialog";

const TITLE_ID = "event-modal-title";

export function EventModal({
  event,
  pricesHref,
  onClose,
}: {
  event: DiscoveryEvent | null;
  pricesHref: string;
  onClose: () => void;
}) {
  const t = useTranslations("mapHome.details");
  const touch = useTouchLayout();
  useBackCloses(touch && event !== null, onClose);
  return (
    <MapHomeDialog open={event !== null} onClose={onClose} labelledBy={TITLE_ID} wide>
      {event && (
        <>
          {!touch && (
            <button type="button" className={styles.close} aria-label={t("close")} onClick={onClose}>
              ×
            </button>
          )}
          <ModalEvent key={event.id} event={event} pricesHref={pricesHref} onClose={onClose} />
        </>
      )}
    </MapHomeDialog>
  );
}

function ModalEvent({
  event,
  pricesHref,
  onClose,
}: {
  event: DiscoveryEvent;
  pricesHref: string;
  onClose: () => void;
}) {
  const touch = useTouchLayout();
  const t = useTranslations("mapHome.details");
  const tPage = useTranslations("eventPage");
  const [page, setPage] = useState<EventPage | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const { pageId } = event;

  useEffect(() => {
    if (!pageId) {
      return;
    }
    let live = true;
    // The details are already here. Without an answer only the photos are missing.
    getEventPage(pageId)
      .then((loaded) => live && setPage(loaded))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [pageId]);

  const media = (
    <>
      <HiddenPhotos media={page?.hiddenMedia ?? null} />
      <EventPhotos media={page?.media ?? []} />
    </>
  );
  const pageLinks = pageId && (
    <>
      <Link href={eventPath(pageId)} className={styles.textLink}>
        {tPage("openPage")}
      </Link>
      <ReportEvent pageId={pageId} />
    </>
  );

  if (touch) {
    return (
      <EventSheet event={event} titleId={TITLE_ID} pricesHref={pricesHref} onClose={onClose}>
        {media}
        {pageLinks}
      </EventSheet>
    );
  }

  return (
    <EventDetails
      event={event}
      titleId={TITLE_ID}
      heading="h2"
      pricesHref={pricesHref}
      showDistance
      actions={
        event.source.kind === "functionalbox" &&
        !event.ticket && (
          <>
            <button
              type="button"
              className={styles.primary}
              onClick={() => setFeedback(event.isDemo ? t("joinDemo") : t("joinUnavailable"))}
            >
              {t("join")}
            </button>
            <p className={styles.feedback} aria-live="polite">
              {feedback}
            </p>
          </>
        )
      }
    >
      {media}
      {pageId && <ShareEvent pageId={pageId} title={event.title} />}
      {pageLinks}
    </EventDetails>
  );
}
