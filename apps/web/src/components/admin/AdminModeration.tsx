"use client";

import { useLocale, useTranslations } from "next-intl";
import { useCallback, useEffect, useState } from "react";
import { PostFrame } from "@/components/event-page/PostFrame";
import { Link } from "@/i18n/navigation";
import {
  decideMedia,
  getModeration,
  settleReport,
  type AdminMedia,
  type AdminReport,
} from "@/lib/admin-api";
import { eventPath, looksPrivate, PLATFORM_NAMES } from "@/lib/event-page/api";
import styles from "./admin.module.css";

const ORDER = ["pending", "approved", "rejected"] as const;

export function AdminModeration() {
  const t = useTranslations("admin.moderation");
  const tReasons = useTranslations("eventPage.report.reasons");
  const locale = useLocale();
  const [data, setData] = useState<{ media: AdminMedia[]; reports: AdminReport[] } | null>(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);

  const reload = useCallback(
    () =>
      getModeration()
        .then((next) => {
          setData(next);
          setFailed(false);
        })
        .catch(() => setFailed(true)),
    [],
  );

  useEffect(() => {
    void reload();
  }, [reload]);

  async function run(action: Promise<void>) {
    setBusy(true);
    try {
      await action;
      await reload();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1 className={styles.pageTitle}>{t("title")}</h1>
      <p className={styles.intro}>{t("intro")}</p>
      {failed && (
        <p className={styles.banner} role="alert">
          {t("error")}
        </p>
      )}
      {!data && !failed && <p className={styles.state}>{t("loading")}</p>}
      {data && (
        <>
          <h2 className={styles.sectionTitle}>{t("reports", { count: data.reports.length })}</h2>
          {data.reports.length === 0 && <p className={styles.state}>{t("noReports")}</p>}
          {data.reports.map((report) => (
            <article key={report.id} className={styles.item}>
              <div>
                <Link href={eventPath(report.event_id)}>{report.event_name}</Link>
                <p>
                  <strong>{tReasons(report.reason)}</strong>
                  {report.message && `: ${report.message}`}
                </p>
                <p className={styles.muted}>
                  {new Intl.DateTimeFormat(locale, {
                    dateStyle: "medium",
                    timeStyle: "short",
                  }).format(new Date(report.created_at))}
                </p>
              </div>
              <div className={styles.rowActions}>
                {data.media
                  .filter((m) => m.event_id === report.event_id && m.status === "approved")
                  .map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      className={styles.danger}
                      disabled={busy}
                      title={m.url}
                      onClick={() => void run(decideMedia(m.id, "rejected"))}
                    >
                      {t("hidePlatform", { platform: PLATFORM_NAMES[m.platform] })}
                    </button>
                  ))}
                <button
                  type="button"
                  className={styles.button}
                  disabled={busy}
                  onClick={() => void run(settleReport(report.id))}
                >
                  {t("settle")}
                </button>
              </div>
            </article>
          ))}

          {ORDER.map((status) => {
            const items = data.media.filter((m) => m.status === status);
            return (
              <section key={status}>
                <h2 className={styles.sectionTitle}>
                  {t(`status.${status}`, { count: items.length })}
                </h2>
                {items.length === 0 && <p className={styles.state}>{t("none")}</p>}
                {items.map((m) => (
                  <article key={m.id} className={styles.item}>
                    <div>
                      <Link href={`/adminx7ua/events/${m.event_id}/edit`}>{m.event_name}</Link>
                      <p>
                        <a href={m.url} target="_blank" rel="noopener noreferrer">
                          {m.url}
                        </a>
                      </p>
                      <p className={styles.muted}>{m.owner_email}</p>
                      {looksPrivate(m.url) && <p>{t("private")}</p>}
                      {preview === m.id && <PostFrame media={m} />}
                    </div>
                    <div className={styles.rowActions}>
                      <button
                        type="button"
                        className={styles.button}
                        aria-expanded={preview === m.id}
                        onClick={() => setPreview(preview === m.id ? null : m.id)}
                      >
                        {t(preview === m.id ? "closePreview" : "preview")}
                      </button>
                      {status !== "approved" && (
                        <button
                          type="button"
                          className={`${styles.button} ${styles.primary}`}
                          disabled={busy}
                          onClick={() => void run(decideMedia(m.id, "approved"))}
                        >
                          {t("approve")}
                        </button>
                      )}
                      {status !== "rejected" && (
                        <button
                          type="button"
                          className={styles.danger}
                          disabled={busy}
                          onClick={() => void run(decideMedia(m.id, "rejected"))}
                        >
                          {t(status === "approved" ? "hide" : "reject")}
                        </button>
                      )}
                    </div>
                  </article>
                ))}
              </section>
            );
          })}
        </>
      )}
    </main>
  );
}
