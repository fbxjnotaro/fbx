"use client";

import { useTranslations } from "next-intl";
import { useEffect, useEffectEvent, useRef, useState, type ReactNode } from "react";
import { useBackCloses } from "@/hooks/use-back-closes";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import styles from "@/components/event-page/event-page.module.css";
import { EventPhotos } from "@/components/event-page/EventPhotos";
import { HiddenPhotos } from "@/components/event-page/HiddenPhotos";
import { ReportEvent } from "@/components/event-page/ReportEvent";
import { Link } from "@/i18n/navigation";
import { eventPath, getEventPage, type EventPage } from "@/lib/event-page/api";
import type { DiscoveryEvent } from "@/lib/map-home/types";
import { eventCardId } from "./event-card-id";
import { EventSheet } from "./EventSheet";
import { MapHomeDialog } from "./MapHomeDialog";
import mapStyles from "./map-home.module.css";

const TITLE_ID = "event-modal-title";

/** One event: over the map on phones and tablets, beside the list on a computer. */
export function EventModal({
  event,
  pricesHref,
  onClose,
}: {
  event: DiscoveryEvent | null;
  pricesHref: string;
  onClose: () => void;
}) {
  const touch = useTouchLayout();
  useBackCloses(touch && event !== null, onClose);
  const details = event && (
    <ModalEvent key={event.id} event={event} pricesHref={pricesHref} onClose={onClose} />
  );
  if (touch) {
    return (
      <MapHomeDialog open={event !== null} onClose={onClose} labelledBy={TITLE_ID} wide>
        {details}
      </MapHomeDialog>
    );
  }
  return (
    event && (
      <EventPanel eventId={event.id} onClose={onClose}>
        {details}
      </EventPanel>
    )
  );
}

/** Not modal: the list and the map stay in use beside it. */
function EventPanel({
  eventId,
  onClose,
  children,
}: {
  eventId: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLElement>(null);
  const close = useEffectEvent(onClose);

  useEffect(() => {
    const panel = ref.current;
    panel?.focus({ preventScroll: true });
    return () => {
      // Closed from inside: the keyboard goes on at the event's row.
      if (panel?.contains(document.activeElement) || document.activeElement === document.body) {
        document
          .getElementById(eventCardId(eventId))
          ?.querySelector("button")
          ?.focus({ preventScroll: true });
      }
    };
  }, [eventId]);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && !document.querySelector("dialog[open]")) {
        close();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, []);

  return (
    <aside
      ref={ref}
      role="dialog"
      tabIndex={-1}
      aria-labelledby={TITLE_ID}
      className={mapStyles.panel}
    >
      {children}
    </aside>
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
  const tPage = useTranslations("eventPage");
  const [page, setPage] = useState<EventPage | null>(null);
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

  return (
    <EventSheet event={event} titleId={TITLE_ID} pricesHref={pricesHref} onClose={onClose}>
      <HiddenPhotos media={page?.hiddenMedia ?? null} />
      <EventPhotos media={page?.media ?? []} />
      {pageId && (
        <>
          <Link href={eventPath(pageId)} className={styles.textLink}>
            {tPage("openPage")}
          </Link>
          <ReportEvent pageId={pageId} />
        </>
      )}
    </EventSheet>
  );
}
