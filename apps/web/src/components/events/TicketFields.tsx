"use client";

import { useLocale, useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import type { EventTickets } from "@/lib/events/organizer-api";
import { formatPrice } from "@/lib/plus/format";
import { TICKET_MODES, type TicketMode } from "@/lib/tickets/tickets-api";
import styles from "./events.module.css";

const MIN_PERCENT = 10;
const MAX_PERCENT = 50;

export type TicketValues = {
  mode: TicketMode | "none";
  twintUrl: string;
  externalUrl: string;
  commission: string;
  feeOnTop: boolean;
};

export function ticketValues(tickets: EventTickets | null | undefined): TicketValues {
  return {
    mode: tickets?.mode ?? "none",
    twintUrl: tickets?.mode === "twint" ? (tickets.url ?? "") : "",
    externalUrl: tickets?.mode === "external" ? (tickets.url ?? "") : "",
    commission: String((tickets?.commission_bps ?? MIN_PERCENT * 100) / 100),
    feeOnTop: tickets?.fee_on_top ?? false,
  };
}

export function ticketPayload(values: TicketValues): Partial<EventTickets> | null {
  switch (values.mode) {
    case "none":
      return null;
    case "fbx":
      return {
        mode: "fbx",
        commission_bps: Math.round(Number(values.commission) * 100),
        fee_on_top: values.feeOnTop,
      };
    case "twint":
      return { mode: "twint", url: values.twintUrl.trim() };
    case "external":
      return { mode: "external", url: values.externalUrl.trim() };
    case "on_site":
      return { mode: "on_site" };
  }
}

/** Core answers in English. These are the answers a person can cause here, in their language. */
export function useTicketError(
  mode: TicketValues["mode"],
): (field: string, message: string) => string | null {
  const t = useTranslations("events.form.tickets.errors");
  return (field, message) => {
    if (field === "to_datetime" && message.startsWith("Tickets are already sold")) {
      return t("to_datetime");
    }
    if (mode === "none") {
      return null;
    }
    const limits = { min: MIN_PERCENT, max: MAX_PERCENT };
    switch (field) {
      case "tickets":
        return mode === "fbx" ? t("tickets") : null;
      case "commission_bps":
        return t("commission_bps", limits);
      case "ticket_url":
        return mode === "twint" ? t("twint") : t("external");
      case "currency":
      case "price_cents":
        return mode === "fbx" || mode === "twint" ? t(field) : null;
      default:
        return null;
    }
  };
}

export function TicketFields({
  id,
  values,
  priceCents,
  hasSeller,
  errors,
  onChange,
}: {
  id: string;
  values: TicketValues;
  priceCents: number;
  hasSeller: boolean;
  errors: Record<string, string>;
  onChange: (values: TicketValues) => void;
}) {
  const t = useTranslations("events.form.tickets");
  const locale = useLocale();
  const set = (change: Partial<TicketValues>) => onChange({ ...values, ...change });

  const bps = Math.round(Number(values.commission) * 100);
  const commission = Math.floor((priceCents * bps + 5000) / 10000);
  const visitor = values.feeOnTop ? priceCents + commission : priceCents;
  const money = (cents: number) => formatPrice(cents, "CHF", locale);
  const url = values.mode === "twint" ? "twintUrl" : "externalUrl";

  return (
    <section className={styles.section} aria-labelledby={`${id}-tickets`}>
      <h2 id={`${id}-tickets`} className={styles.sectionTitle}>
        {t("title")}
      </h2>
      <div role="radiogroup" aria-labelledby={`${id}-tickets`} className={styles.choices}>
        {(["none", ...TICKET_MODES] as const).map((mode) => {
          const locked = mode === "fbx" && !hasSeller;
          return (
            <div key={mode}>
              <label className={styles.check}>
                <input
                  type="radio"
                  name={`${id}-ticket-mode`}
                  checked={values.mode === mode}
                  disabled={locked}
                  aria-describedby={`${id}-ticket-${mode}`}
                  onChange={() => set({ mode })}
                />
                <strong>{t(mode)}</strong>
              </label>
              <p id={`${id}-ticket-${mode}`} className={styles.hint}>
                {t(`${mode}Hint`)}
                {locked && (
                  <>
                    {" "}
                    {t("fbxNeedsSeller")} <Link href="/sell">{t("fbxSetup")}</Link>
                  </>
                )}
              </p>
            </div>
          );
        })}
      </div>
      {errors.tickets && <p className={styles.error}>{errors.tickets}</p>}

      {(values.mode === "twint" || values.mode === "external") && (
        <div className={`${styles.field} ${styles.spaced}`}>
          <label htmlFor={`${id}-ticket_url`}>
            {values.mode === "twint" ? t("twintLink") : t("externalLink")}
          </label>
          <input
            id={`${id}-ticket_url`}
            inputMode="url"
            required
            className={styles.input}
            placeholder={
              values.mode === "twint" ? "https://go.twint.ch/1/e/tw?tw=acq.…" : "https://…"
            }
            aria-invalid={errors.ticket_url ? true : undefined}
            aria-describedby={`${id}-ticket_url-note`}
            value={values[url]}
            onChange={(e) => set({ [url]: e.target.value })}
          />
          <p
            id={`${id}-ticket_url-note`}
            className={errors.ticket_url ? styles.error : styles.hint}
          >
            {errors.ticket_url ?? (values.mode === "twint" ? t("twintLinkHint") : null)}
          </p>
        </div>
      )}

      {values.mode === "fbx" && (
        <div className={`${styles.grid} ${styles.spaced}`}>
          <div className={styles.field}>
            <label htmlFor={`${id}-commission_bps`}>{t("commission")}</label>
            <input
              id={`${id}-commission_bps`}
              type="number"
              required
              min={MIN_PERCENT}
              max={MAX_PERCENT}
              step={0.01}
              className={styles.input}
              aria-invalid={errors.commission_bps ? true : undefined}
              aria-describedby={`${id}-commission_bps-note`}
              value={values.commission}
              onChange={(e) => set({ commission: e.target.value })}
            />
            <p
              id={`${id}-commission_bps-note`}
              className={errors.commission_bps ? styles.error : styles.hint}
            >
              {errors.commission_bps ?? t("commissionHint", { min: MIN_PERCENT })}
            </p>
          </div>
          <fieldset className={styles.statusGroup}>
            <legend className={styles.label}>{t("who")}</legend>
            {[false, true].map((onTop) => (
              <label key={String(onTop)} className={styles.check}>
                <input
                  type="radio"
                  name={`${id}-fee`}
                  checked={values.feeOnTop === onTop}
                  onChange={() => set({ feeOnTop: onTop })}
                />
                {onTop ? t("onTop") : t("included")}
              </label>
            ))}
          </fieldset>
          {priceCents > 0 && bps > 0 && (
            <dl className={`${styles.split} ${styles.wide}`} aria-live="polite">
              <div>
                <dt>{t("visitorPays")}</dt>
                <dd>{money(visitor)}</dd>
              </div>
              <div>
                <dt>{t("fbxGets")}</dt>
                <dd>{money(commission)}</dd>
              </div>
              <div>
                <dt>{t("youGet")}</dt>
                <dd>{money(visitor - commission)}</dd>
              </div>
            </dl>
          )}
        </div>
      )}
    </section>
  );
}
