"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState, type ToggleEvent } from "react";
import { Link } from "@/i18n/navigation";
import { CoreApiError } from "@/lib/core-api";
import {
  deleteEvent,
  formatEventTime,
  isOnMap,
  listMyEvents,
  type OrganizerEvent,
} from "@/lib/events/organizer-api";
import { Icon } from "@/components/Icon";
import { DateLeaf } from "@/components/map-home/EventRow";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import { formatTime, shortPlace } from "@/lib/map-home/format";
import { kindKey } from "@/lib/map-home/types";
import { CsvGuide } from "./CsvGuide";
import { ShareInstagram, canPromote } from "./ShareInstagram";
import styles from "./events.module.css";

type ListState =
  | { status: "loading" }
  | { status: "failed"; signIn: boolean }
  | { status: "ready"; events: OrganizerEvent[] };

/** The last card's menu would open behind the bottom tabs. */
function showMenu({ currentTarget }: ToggleEvent<HTMLDetailsElement>) {
  if (currentTarget.open) {
    currentTarget.lastElementChild?.scrollIntoView({ block: "nearest" });
  }
}

export function EventsList({
  photosWait = false,
  share = null,
}: {
  photosWait?: boolean;
  /** The event just published: its sharing opens by itself. */
  share?: string | null;
}) {
  const t = useTranslations("events");
  const tNav = useTranslations("appShell.nav");
  const touch = useTouchLayout();
  const locale = useLocale();
  const [attempt, setAttempt] = useState(0);
  const [settled, setSettled] = useState<{ attempt: number; state: ListState } | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [sharing, setSharing] = useState(share);
  const state: ListState =
    settled?.attempt === attempt ? settled.state : { status: "loading" };

  useEffect(() => {
    let live = true;
    listMyEvents()
      .then((events) => live && setSettled({ attempt, state: { status: "ready", events } }))
      .catch((error: unknown) => {
        const signIn = error instanceof CoreApiError && error.status === 401;
        if (live) {
          setSettled({ attempt, state: { status: "failed", signIn } });
        }
      });
    return () => {
      live = false;
    };
  }, [attempt]);

  const shared =
    state.status === "ready" ? state.events.find((event) => event.id === sharing) : undefined;

  async function onDelete(event: OrganizerEvent) {
    if (!window.confirm(t("list.confirmDelete", { title: event.name }))) {
      return;
    }
    setDeleting(event.id);
    try {
      await deleteEvent(event.id);
      setSettled((current) =>
        current?.state.status === "ready"
          ? {
              attempt: current.attempt,
              state: {
                status: "ready",
                events: current.state.events.filter((e) => e.id !== event.id),
              },
            }
          : current,
      );
    } catch (error) {
      const held = error instanceof CoreApiError && error.message === "event_has_orders";
      window.alert(held ? t("errors.hasPlaces") : t("errors.delete"));
    } finally {
      setDeleting(null);
    }
  }

  /** Tickets first where they are sold, else editing. The rest is one tap further. */
  function cardActions(event: OrganizerEvent) {
    const edit = (
      <Link key="edit" href={`/events/${event.id}/edit`} className={styles.button}>
        <Icon name="edit" size={18} />
        {t("list.edit")}
      </Link>
    );
    const share = canPromote(event) && (
      <button
        key="share"
        type="button"
        aria-label={t("share.open")}
        className={styles.button}
        onClick={() => setSharing(event.id)}
      >
        <Icon name="share" size={18} />
        Instagram
      </button>
    );
    const main = event.has_sales ? (
      <Link href={`/events/${event.id}/sales`} className={styles.button}>
        <Icon name="ticket" size={18} />
        {t("list.tickets")}
      </Link>
    ) : (
      edit
    );
    return (
      <div className={styles.cardActions}>
        {main}
        {share}
        <details name="event-actions" className={styles.more} onToggle={showMenu}>
          <summary className={styles.button} aria-label={t("list.more")}>
            <Icon name="more" size={20} />
          </summary>
          <div className={styles.moreMenu}>
            {event.has_sales && edit}
            {event.has_page && (
              <Link href={`/e/${event.id}`} className={styles.button}>
                <Icon name="link" size={18} />
                {t("list.page")}
              </Link>
            )}
            <button
              type="button"
              className={`${styles.button} ${styles.danger}`}
              disabled={deleting === event.id}
              onClick={() => void onDelete(event)}
            >
              {t("list.delete")}
            </button>
          </div>
        </details>
      </div>
    );
  }

  return (
    <main className={styles.page}>
      {touch && (
        <div className={styles.touchHead}>
          <h1 className={styles.title}>{tNav("myEvents")}</h1>
          <Link href="/events/new" className={`${styles.button} ${styles.primary}`}>
            <Icon name="add" size={20} />
            {t("list.new")}
          </Link>
          <details name="event-actions" className={styles.more} onToggle={showMenu}>
            <summary className={styles.button} aria-label={t("list.more")}>
              <Icon name="more" size={20} />
            </summary>
            <div className={styles.moreMenu}>
              <Link href="/events/import" className={styles.button}>
                {t("list.import")}
              </Link>
              <CsvGuide />
            </div>
          </details>
        </div>
      )}
      {!touch && (
        <div className={styles.head}>
          <div>
            <h1 className={styles.title}>{t("list.title")}</h1>
            <p className={styles.subtitle}>{t("list.subtitle")}</p>
          </div>
          <div className={styles.actions}>
            <Link href="/events/import" className={styles.button}>
              {t("list.import")}
            </Link>
            <a
              href="https://www.moderncsv.com/"
              target="_blank"
              rel="noopener noreferrer"
              className={styles.button}
            >
              {t("list.csvEditor")}
              <span className="sr-only"> {t("list.newTab")}</span>
            </a>
            <CsvGuide />
            <Link href="/events/new" className={`${styles.button} ${styles.primary}`}>
              {t("list.new")}
            </Link>
          </div>
        </div>
      )}

      {photosWait && (
        <p className={`${styles.banner} ${styles.bannerOk}`} role="status">
          {t("list.photosWait")}
        </p>
      )}
      {state.status === "loading" && (
        <p className={styles.state} role="status">
          {t("list.loading")}
        </p>
      )}
      {state.status === "failed" && (
        <div className={styles.banner} role="alert">
          <p>{state.signIn ? t("errors.signIn") : t("errors.load")}</p>
          {!state.signIn && (
            <button
              type="button"
              className={styles.button}
              onClick={() => setAttempt((value) => value + 1)}
            >
              {t("errors.retry")}
            </button>
          )}
        </div>
      )}
      {state.status === "ready" && state.events.length === 0 && (
        <p className={styles.state}>{t("list.empty")}</p>
      )}
      {touch && state.status === "ready" && state.events.length > 0 && (
        <ul className={styles.cards}>
          {state.events.map((event) => {
            const startsAt = new Date(event.starts_at);
            const when = {
              startsAt,
              endsAt: new Date(event.ends_at),
              timeZone: event.timezone,
              isAllDay: event.is_all_day,
            };
            return (
              <li key={event.id} className={styles.card}>
                <div className={styles.cardHead}>
                  <DateLeaf date={startsAt} timeZone={event.timezone} kind={kindKey(event.kind)} />
                  <div>
                    <h2 className={styles.eventName}>{event.name}</h2>
                    <p className={styles.muted}>
                      {[formatTime(when, locale), shortPlace(event.location)]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                    <p className={styles.muted}>
                      <span className={styles.badge} data-status={event.status}>
                        {t(`status.${event.status}`)}
                      </span>
                      {!event.is_public && ` ${t("list.private")}`}
                      {event.status === "published" && !isOnMap(event) && ` ${t("list.notOnMap")}`}
                    </p>
                  </div>
                </div>
                {cardActions(event)}
              </li>
            );
          })}
        </ul>
      )}
      {!touch && state.status === "ready" && state.events.length > 0 && (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">{t("list.columns.event")}</th>
                <th scope="col">{t("list.columns.when")}</th>
                <th scope="col">{t("list.columns.status")}</th>
                <th scope="col">
                  <span className="sr-only">{t("list.columns.actions")}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {state.events.map((event) => (
                <tr key={event.id}>
                  <td>
                    <div className={styles.eventName}>{event.name}</div>
                    <div className={styles.muted}>{event.location}</div>
                  </td>
                  <td>{formatEventTime(event, locale)}</td>
                  <td>
                    <span className={styles.badge} data-status={event.status}>
                      {t(`status.${event.status}`)}
                    </span>
                    <div className={styles.muted}>
                      {event.is_public ? t("list.public") : t("list.private")} ·{" "}
                      {isOnMap(event) ? t("list.onMap") : t("list.notOnMap")}
                    </div>
                  </td>
                  <td>
                    <div className={styles.rowActions}>
                      {event.has_page && (
                        <Link href={`/e/${event.id}`} className={styles.button}>
                          {t("list.page")}
                        </Link>
                      )}
                      {canPromote(event) && (
                        <button
                          type="button"
                          className={styles.button}
                          onClick={() => setSharing(event.id)}
                        >
                          {t("share.open")}
                        </button>
                      )}
                      {event.has_sales && (
                        <Link href={`/events/${event.id}/sales`} className={styles.button}>
                          {t("list.tickets")}
                        </Link>
                      )}
                      <Link href={`/events/${event.id}/edit`} className={styles.button}>
                        {t("list.edit")}
                      </Link>
                      <button
                        type="button"
                        className={`${styles.button} ${styles.danger}`}
                        disabled={deleting === event.id}
                        onClick={() => void onDelete(event)}
                      >
                        {t("list.delete")}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {shared && canPromote(shared) && (
        <ShareInstagram
          key={shared.id}
          event={shared}
          onClose={() => {
            setSharing(null);
            // A reload must not open it again.
            const url = new URL(window.location.href);
            url.searchParams.delete("share");
            window.history.replaceState(window.history.state, "", url);
          }}
        />
      )}
    </main>
  );
}
