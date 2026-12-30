"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type FormEvent } from "react";
import { REPORT_REASONS, reportEvent, type ReportReason } from "@/lib/event-page/api";
import styles from "./event-page.module.css";

export function ReportEvent({ pageId }: { pageId: string }) {
  const t = useTranslations("eventPage.report");
  const id = useId();
  const [reason, setReason] = useState<ReportReason | "">("");
  const [message, setMessage] = useState("");
  const [state, setState] = useState<"idle" | "sending" | "sent" | "failed">("idle");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!reason) {
      return;
    }
    setState("sending");
    try {
      await reportEvent(pageId, reason, message);
      setState("sent");
    } catch {
      setState("failed");
    }
  }

  if (state === "sent") {
    return (
      <p className={styles.note} role="status">
        {t("sent")}
      </p>
    );
  }
  return (
    <details className={styles.report}>
      <summary>{t("open")}</summary>
      <form onSubmit={(event) => void onSubmit(event)}>
        <label htmlFor={`${id}-reason`}>{t("reason")}</label>
        <select
          id={`${id}-reason`}
          required
          value={reason}
          onChange={(event) => setReason(event.target.value as ReportReason | "")}
        >
          <option value="">{t("choose")}</option>
          {REPORT_REASONS.map((value) => (
            <option key={value} value={value}>
              {t(`reasons.${value}`)}
            </option>
          ))}
        </select>
        <label htmlFor={`${id}-message`}>{t("message")}</label>
        <textarea
          id={`${id}-message`}
          maxLength={500}
          rows={3}
          value={message}
          onChange={(event) => setMessage(event.target.value)}
        />
        <button type="submit" className={styles.secondary} disabled={state === "sending"}>
          {t("send")}
        </button>
        {state === "failed" && <p role="alert">{t("failed")}</p>}
      </form>
    </details>
  );
}
