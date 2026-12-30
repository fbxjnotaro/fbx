"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useId, useState, type FormEvent } from "react";
import plusStyles from "@/components/plus/plus.module.css";
import { useSessionUser } from "@/components/RequireAuth";
import sellStyles from "@/components/sell/sell.module.css";
import { COMPANY } from "@/content/company";
import { useRouter } from "@/i18n/navigation";
import {
  closureErrorKey,
  confirmClosure,
  fetchClosureStatus,
  sendClosureCode,
  type ClosureError,
  type ClosureStatus,
} from "@/lib/account/closure-api";
import { formatDay } from "@/lib/plus/format";
import styles from "./account.module.css";

export function CloseAccount() {
  const t = useTranslations("account");
  const user = useSessionUser();
  const [status, setStatus] = useState<ClosureStatus | "loading" | "failed">("loading");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let live = true;
    fetchClosureStatus().then(
      (found) => live && setStatus(found),
      () => live && setStatus("failed"),
    );
    return () => {
      live = false;
    };
  }, [attempt]);

  return (
    <>
      <section className={plusStyles.panel}>
        <h2 className={plusStyles.panelTitle}>{t("email")}</h2>
        <p className={styles.email}>{user?.email}</p>
      </section>
      <section className={plusStyles.panel} aria-labelledby="close-account">
        <h2 id="close-account" className={plusStyles.panelTitle}>
          {t("close.title")}
        </h2>
        {status === "loading" ? (
          <p role="status">{t("close.loading")}</p>
        ) : status === "failed" ? (
          <>
            <p role="alert">{t("close.loadFailed")}</p>
            <button
              type="button"
              className={plusStyles.button}
              onClick={() => {
                setStatus("loading");
                setAttempt((count) => count + 1);
              }}
            >
              {t("close.retry")}
            </button>
          </>
        ) : status.blocked_by ? (
          <p>{t(`close.blocked.${status.blocked_by}`, { email: COMPANY.email })}</p>
        ) : (
          <Closure status={status} email={user?.email ?? ""} />
        )}
      </section>
    </>
  );
}

function Closure({ status, email }: { status: ClosureStatus; email: string }) {
  const t = useTranslations("account.close");
  const locale = useLocale();
  const router = useRouter();
  const inputId = useId();
  const [emailed, setEmailed] = useState(false);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ClosureError | null>(null);

  async function run(request: () => Promise<void>) {
    if (busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await request();
    } catch (problem) {
      setError(closureErrorKey(problem));
    } finally {
      setBusy(false);
    }
  }

  const send = () =>
    void run(async () => {
      await sendClosureCode(locale);
      setCode("");
      setEmailed(true);
    });

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void run(async () => {
      await confirmClosure(code, locale);
      router.replace("/account-closed");
    });
  }

  const problem = error && (
    <p className={plusStyles.problem} role="alert">
      {t(`errors.${error}`)}
    </p>
  );

  return (
    <>
      <p>{t("intro")}</p>
      <ul className={styles.effects}>
        <li>{t("profile")}</li>
        {status.events > 0 && <li>{t("events", { count: status.events })}</li>}
        {status.plus && (
          <li>
            {status.plus_paid_until
              ? t("plusPaid", { day: formatDay(status.plus_paid_until, locale) })
              : t("plusUnpaid")}
          </li>
        )}
        {status.tickets > 0 && <li>{t("tickets", { count: status.tickets })}</li>}
        {status.payments && <li>{t("payments")}</li>}
      </ul>
      {status.plus_paid_until && <p>{t("plusHint", { email: COMPANY.email })}</p>}
      <p className={styles.final}>{t("final")}</p>
      {emailed ? (
        <form onSubmit={onSubmit}>
          <p className={sellStyles.notice} role="status">
            {t("codeSent", { email })}
          </p>
          <label htmlFor={inputId} className={sellStyles.label}>
            {t("code")}
          </label>
          <input
            id={inputId}
            className={sellStyles.textInput}
            value={code}
            maxLength={40}
            required
            autoComplete="one-time-code"
            inputMode="numeric"
            onChange={(event) => setCode(event.target.value)}
          />
          {problem}
          <div className={plusStyles.actions}>
            <button
              type="submit"
              className={`${plusStyles.button} ${styles.danger}`}
              disabled={busy || code.trim() === ""}
            >
              {busy ? t("working") : t("confirm")}
            </button>
          </div>
          <button type="button" className={sellStyles.linkButton} disabled={busy} onClick={send}>
            {t("sendAgain")}
          </button>
        </form>
      ) : (
        <>
          {problem}
          <div className={plusStyles.actions}>
            <button type="button" className={plusStyles.button} disabled={busy} onClick={send}>
              {t("send")}
            </button>
          </div>
        </>
      )}
    </>
  );
}
