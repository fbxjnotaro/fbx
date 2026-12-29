"use client";

import { useLocale, useTranslations } from "next-intl";
import { useId, useState, type ChangeEvent } from "react";
import { Link } from "@/i18n/navigation";
import { CoreApiError } from "@/lib/core-api";
import {
  importEventsFile,
  templateUrl,
  type BulkResult,
  type EventSource,
} from "@/lib/events/organizer-api";
import styles from "./events.module.css";

type ImportState =
  | { step: "pick" }
  | { step: "checking"; file: File }
  | { step: "preview"; file: File; result: BulkResult }
  | { step: "importing"; file: File; result: BulkResult }
  | { step: "done"; created: number; updated: number }
  | { step: "failed"; message: string };

const EMPTY_RESULT: BulkResult = { rows: [], errors: [], created: [], updated: [] };

export function EventImport({
  returnHref = "/events",
  source = "user",
}: {
  returnHref?: string;
  source?: EventSource;
}) {
  const t = useTranslations("events");
  const locale = useLocale();
  const inputId = useId();
  const [state, setState] = useState<ImportState>({ step: "pick" });

  function failure(error: unknown, file: File): ImportState {
    if (error instanceof CoreApiError && error.errors.length > 0) {
      return { step: "preview", file, result: { ...EMPTY_RESULT, errors: error.errors } };
    }
    const signIn = error instanceof CoreApiError && error.status === 401;
    return { step: "failed", message: signIn ? t("errors.signIn") : t("errors.import") };
  }

  async function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    setState({ step: "checking", file });
    try {
      setState({ step: "preview", file, result: await importEventsFile(file, true, source) });
    } catch (error) {
      setState(failure(error, file));
    }
  }

  async function onConfirm(file: File, result: BulkResult) {
    setState({ step: "importing", file, result });
    try {
      const done = await importEventsFile(file, false, source);
      setState({ step: "done", created: done.created.length, updated: done.updated.length });
    } catch (error) {
      setState(failure(error, file));
    }
  }

  const preview = state.step === "preview" || state.step === "importing" ? state : null;
  const ready = preview ? preview.result.rows.length : 0;
  const problems = preview ? preview.result.errors.length : 0;

  return (
    <main className={styles.page}>
      <Link href={returnHref} className={styles.backLink}>
        ← {t("form.back")}
      </Link>
      <h1 className={styles.title}>{t("import.title")}</h1>
      <p className={styles.subtitle}>{t("import.intro")}</p>

      <section className={`${styles.section} ${styles.spaced}`}>
        <h2 className={styles.sectionTitle}>{t("import.templateTitle")}</h2>
        <div className={styles.actions}>
          <a href={templateUrl("csv")} className={styles.button} download>
            {t("import.templateCsv")}
          </a>
          <a href={templateUrl("xlsx")} className={styles.button} download>
            {t("import.templateXlsx")}
          </a>
        </div>
        <p className={styles.hint}>{t("import.templateHint")}</p>
      </section>

      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>{t("import.uploadTitle")}</h2>
        <label htmlFor={inputId} className={styles.label}>
          {t("import.fileLabel")}
        </label>
        <input
          id={inputId}
          type="file"
          className={styles.fileInput}
          accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          disabled={state.step === "checking" || state.step === "importing"}
          onChange={(event) => void onFile(event)}
        />
        {state.step === "checking" && (
          <p className={styles.hint} role="status">
            {t("import.checking", { file: state.file.name })}
          </p>
        )}
      </section>

      {state.step === "failed" && (
        <p className={styles.banner} role="alert">
          {state.message}
        </p>
      )}

      {state.step === "done" && (
        <div className={`${styles.banner} ${styles.bannerOk}`} role="status">
          <p>{t("import.done", { created: state.created, updated: state.updated })}</p>
          <div className={styles.actions}>
            <Link href={returnHref} className={`${styles.button} ${styles.primary}`}>
              {t("import.viewEvents")}
            </Link>
            <button type="button" className={styles.button} onClick={() => setState({ step: "pick" })}>
              {t("import.another")}
            </button>
          </div>
        </div>
      )}

      {preview && (
        <section className={styles.section} aria-live="polite">
          <h2 className={styles.sectionTitle}>{preview.file.name}</h2>
          <p className={problems > 0 ? styles.error : styles.hint}>
            {t("import.summary", { ready, problems })}
          </p>

          {problems > 0 && (
            <>
              <h3 className={styles.label}>{t("import.errorsTitle")}</h3>
              <div className={styles.tableWrap}>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th scope="col">{t("import.columns.row")}</th>
                      <th scope="col">{t("import.columns.field")}</th>
                      <th scope="col">{t("import.columns.problem")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {preview.result.errors.map((error, index) => (
                      <tr key={index}>
                        <td>{error.row ?? t("import.wholeFile")}</td>
                        <td>{error.field ?? "—"}</td>
                        <td>{error.message}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}

          {ready > 0 && (
            <>
              <h3 className={`${styles.label} ${styles.spaced}`}>
                {t("import.rowsTitle")}
              </h3>
              <div className={styles.tableWrap}>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th scope="col">{t("import.columns.row")}</th>
                      <th scope="col">{t("import.columns.title")}</th>
                      <th scope="col">{t("import.columns.starts")}</th>
                      <th scope="col">{t("import.columns.status")}</th>
                      <th scope="col">{t("import.columns.action")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {preview.result.rows.map((row) => (
                      <tr key={row.row}>
                        <td>{row.row}</td>
                        <td className={styles.eventName}>{row.title}</td>
                        <td>
                          {new Date(row.starts_at).toLocaleString(locale, {
                            dateStyle: "medium",
                            timeStyle: "short",
                          })}
                        </td>
                        <td>
                          <span className={styles.badge} data-status={row.status}>
                            {t(`status.${row.status}`)}
                          </span>
                        </td>
                        <td>{t(`import.actions.${row.action}`)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}

          {ready > 0 && (
            <div className={`${styles.footer} ${styles.spaced}`}>
              <button
                type="button"
                className={`${styles.button} ${styles.primary}`}
                disabled={problems > 0 || state.step === "importing"}
                onClick={() => void onConfirm(preview.file, preview.result)}
              >
                {state.step === "importing"
                  ? t("import.importing")
                  : t("import.confirm", { count: ready })}
              </button>
            </div>
          )}
        </section>
      )}
    </main>
  );
}
