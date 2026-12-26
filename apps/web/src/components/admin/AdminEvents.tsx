"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useMemo, useState } from "react";
import { Link } from "@/i18n/navigation";
import { listAdminEvents, type AdminEvent } from "@/lib/admin-api";
import { CoreApiError } from "@/lib/core-api";
import { bulkDeleteEvents, deleteEvent, formatEventTime } from "@/lib/events/organizer-api";
import styles from "./admin.module.css";

type OriginFilter = "all" | "user" | "imported";

export function AdminEvents() {
  const t = useTranslations("admin.events");
  const tStatus = useTranslations("events.status");
  const locale = useLocale();
  const [origin, setOrigin] = useState<OriginFilter>("all");
  const [status, setStatus] = useState("");
  const [query, setQuery] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [events, setEvents] = useState<AdminEvent[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let live = true;
    setError(null);
    listAdminEvents({
      source: origin === "all" ? undefined : origin,
      status: status ? (status as AdminEvent["status"]) : undefined,
      q: query.trim() || undefined,
    })
      .then((rows) => {
        if (!live) return;
        setEvents(rows);
        setSelected([]);
      })
      .catch((err: unknown) => {
        if (!live) return;
        setEvents([]);
        setError(err instanceof CoreApiError && err.status === 403 ? t("forbidden") : t("loadError"));
      });
    return () => {
      live = false;
    };
  }, [attempt, origin, query, status, t]);

  const allSelected = useMemo(
    () => Boolean(events?.length) && selected.length === events?.length,
    [events, selected],
  );

  async function removeOne(event: AdminEvent) {
    if (!window.confirm(t("confirmDelete", { title: event.name }))) return;
    setBusy(true);
    try {
      await deleteEvent(event.id);
      setAttempt((value) => value + 1);
    } catch {
      window.alert(t("deleteError"));
    } finally {
      setBusy(false);
    }
  }

  async function removeSelected() {
    if (selected.length === 0) return;
    if (!window.confirm(t("confirmBulk", { count: selected.length }))) return;
    setBusy(true);
    try {
      await bulkDeleteEvents(selected);
      setAttempt((value) => value + 1);
    } catch {
      window.alert(t("deleteError"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <div className={styles.toolbar}>
        <div>
          <h1 className={styles.pageTitle}>{t("title")}</h1>
          <p className={styles.intro}>{t("intro")}</p>
        </div>
        <div className={styles.rowActions}>
          <Link href="/adminx7ua/events/import" className={styles.button}>
            {t("import")}
          </Link>
          <Link href="/adminx7ua/events/new" className={`${styles.button} ${styles.primary}`}>
            {t("create")}
          </Link>
        </div>
      </div>

      <div className={styles.toolbar}>
        <div className={styles.filters} role="group" aria-label={t("originLabel")}>
          {(["all", "user", "imported"] as const).map((value) => (
            <button
              key={value}
              type="button"
              className={styles.filter}
              aria-pressed={origin === value}
              onClick={() => setOrigin(value)}
            >
              {t(`origin.${value}`)}
            </button>
          ))}
        </div>
        <label className={styles.field}>
          <span>{t("search")}</span>
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={t("searchPlaceholder")}
          />
        </label>
        <label className={styles.field}>
          <span>{t("status")}</span>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option value="">{t("statusAll")}</option>
            <option value="draft">{tStatus("draft")}</option>
            <option value="published">{tStatus("published")}</option>
            <option value="archived">{tStatus("archived")}</option>
            <option value="pending_outreach">{tStatus("pending_outreach")}</option>
          </select>
        </label>
        <button
          type="button"
          className={styles.danger}
          disabled={busy || selected.length === 0}
          onClick={() => void removeSelected()}
        >
          {t("deleteSelected")}
        </button>
      </div>

      {error && (
        <p className={styles.banner} role="alert">
          {error}
        </p>
      )}
      {events === null && <p className={styles.state}>{t("loading")}</p>}
      {events && events.length === 0 && !error && <p className={styles.state}>{t("empty")}</p>}
      {events && events.length > 0 && (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>
                  <input
                    type="checkbox"
                    checked={allSelected}
                    aria-label={t("selectAll")}
                    onChange={(event) =>
                      setSelected(event.target.checked ? events.map((row) => row.id) : [])
                    }
                  />
                </th>
                <th>{t("columns.event")}</th>
                <th>{t("columns.owner")}</th>
                <th>{t("columns.origin")}</th>
                <th>{t("columns.when")}</th>
                <th>{t("columns.status")}</th>
                <th>
                  <span className="sr-only">{t("columns.actions")}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {events.map((event) => (
                <tr key={event.id}>
                  <td>
                    <input
                      type="checkbox"
                      checked={selected.includes(event.id)}
                      aria-label={t("selectOne", { title: event.name })}
                      onChange={(change) =>
                        setSelected((current) =>
                          change.target.checked
                            ? [...current, event.id]
                            : current.filter((id) => id !== event.id),
                        )
                      }
                    />
                  </td>
                  <td>
                    <div>{event.name}</div>
                    <div className={styles.muted}>{event.location}</div>
                  </td>
                  <td>{event.owner_email ?? event.owner_id}</td>
                  <td>{event.source === "imported" ? t("origin.imported") : t("origin.user")}</td>
                  <td>{formatEventTime(event, locale)}</td>
                  <td>{tStatus(event.status)}</td>
                  <td>
                    <div className={styles.rowActions}>
                      <Link href={`/adminx7ua/events/${event.id}/edit`} className={styles.button}>
                        {t("edit")}
                      </Link>
                      <button
                        type="button"
                        className={styles.danger}
                        disabled={busy}
                        onClick={() => void removeOne(event)}
                      >
                        {t("delete")}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
