"use client";

import { useTranslations } from "next-intl";
import { useId, useRef, type ReactNode } from "react";
import styles from "./events.module.css";

/** Must match `EVENT_COLUMNS` in Core's `event_input.py`. */
const CSV_HEADER =
  "external_id,source_locale,title,description,location,latitude,longitude,from_datetime,to_datetime,timezone,is_all_day,price_cents,currency,member_limit,is_public,kind,tags,free_entry,free_food,free_drink,free_offer,source_name,source_url,organizer_email,commission_bps,recurrence_rule,active";

const RULES = [
  "format",
  "required",
  "timezone",
  "active",
  "coordinates",
  "location",
  "kind",
  "offer",
  "commission",
  "other",
] as const;

const code = (chunks: ReactNode) => <code className={styles.code}>{chunks}</code>;

export function CsvGuide() {
  const t = useTranslations("events.csvGuide");
  const titleId = useId();
  const dialog = useRef<HTMLDialogElement>(null);

  return (
    <>
      <button type="button" className={styles.button} onClick={() => dialog.current?.showModal()}>
        {t("open")}
      </button>
      <dialog
        ref={dialog}
        className={styles.dialog}
        aria-labelledby={titleId}
        onClick={(event) => {
          if (event.target === event.currentTarget) {
            event.currentTarget.close();
          }
        }}
      >
        <div className={styles.dialogBody}>
          <div className={styles.dialogHead}>
            <h2 id={titleId} className={styles.sectionTitle}>
              {t("title")}
            </h2>
            <button type="button" className={styles.button} onClick={() => dialog.current?.close()}>
              {t("close")}
            </button>
          </div>
          <p className={styles.dialogText}>{t("intro")}</p>
          <p className={styles.dialogText}>{t.rich("header", { code })}</p>
          <pre className={styles.codeBlock}>{CSV_HEADER}</pre>
          <ul className={styles.rules}>
            {RULES.map((rule) => (
              <li key={rule}>{t.rich(`rules.${rule}`, { code })}</li>
            ))}
          </ul>
        </div>
      </dialog>
    </>
  );
}
