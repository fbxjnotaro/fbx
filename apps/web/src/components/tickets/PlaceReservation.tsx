"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { CoreApiError } from "@/lib/core-api";
import { formatPrice } from "@/lib/plus/format";
import {
  cancelReservation,
  reservePlace,
  type TicketPage,
} from "@/lib/tickets/tickets-api";
import { Icon } from "@/components/Icon";
import styles from "@/components/plus/plus.module.css";
import touchStyles from "./checkout.module.css";

/** A place that fbx takes no money for: TWINT to the organizer, or paid at the event. */
export function PlaceReservation({
  ticket,
  onChanged,
  onRefused,
}: {
  ticket: TicketPage;
  onChanged: () => void;
  onRefused: (reason: "price_changed" | "sold_out" | "not_on_sale" | "own_event") => void;
}) {
  const t = useTranslations("tickets.place");
  const locale = useLocale();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const held = ticket.reservation;
  const mode = held?.mode ?? ticket.mode;
  const seller = ticket.seller_name || t("theOrganizer");

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setProblem(null);
    try {
      await action();
      onChanged();
    } catch (error) {
      const reason = error instanceof CoreApiError ? error.message : "";
      if (
        reason === "price_changed" ||
        reason === "sold_out" ||
        reason === "not_on_sale" ||
        reason === "own_event"
      ) {
        onRefused(reason);
      } else {
        setProblem(reason === "already_paid" ? t("alreadyPaid") : t("failed"));
      }
    } finally {
      setBusy(false);
    }
  }

  const failure = problem && (
    <p className={styles.problem} role="alert">
      {problem}
    </p>
  );

  if (held) {
    const amount = held.amount_cents
      ? formatPrice(held.amount_cents, held.currency, locale)
      : null;
    return (
      <section className={styles.panel} aria-live="polite">
        <h2 className={styles.panelTitle}>{held.status === "paid" ? t("paid") : t("reserved")}</h2>
        <p>{t("code")}</p>
        <p className={styles.amount}>{held.code}</p>
        <p className={styles.muted}>{t("showCode")}</p>
        {held.pay_url && amount && (
          <>
            <div className={styles.actions}>
              <a
                href={held.pay_url}
                target="_blank"
                rel="noopener noreferrer"
                className={`${styles.button} ${styles.primary}`}
              >
                {t("payNow", { amount })}
              </a>
            </div>
            <p className={styles.muted}>
              {t("payHint")} {t("waiting")}
            </p>
          </>
        )}
        {mode === "twint" && <p className={styles.muted}>{t("direct", { seller })}</p>}
        {mode === "on_site" && amount && held.status === "reserved" && (
          <p className={styles.muted}>
            {amount}. {t("onSite")}
          </p>
        )}
        {failure}
        {held.status === "reserved" && (
          <div className={styles.actions}>
            <button
              type="button"
              className={styles.button}
              disabled={busy}
              onClick={() => {
                if (window.confirm(t("confirmCancel"))) {
                  void run(() => cancelReservation(held.id));
                }
              }}
            >
              {t("cancel")}
            </button>
          </div>
        )}
      </section>
    );
  }

  if (ticket.unavailable) {
    return null;
  }
  return (
    <section className={styles.panel}>
      <p>
        {mode === "twint"
          ? t("direct", { seller })
          : ticket.price_cents === null
            ? t("noPrice")
            : ticket.price_cents > 0
              ? t("onSite")
              : t("free")}
      </p>
      <p className={touchStyles.code}>
        <Icon name="ticket" />
        <span>
          <b>{t("codeSoon")}</b>
          {t("showCode")}
        </span>
      </p>
      {failure}
      <div className={touchStyles.payBar}>
        <button
          type="button"
          className={`${styles.button} ${styles.primary}`}
          disabled={busy}
          onClick={() =>
            void run(() => reservePlace(ticket.event.id, ticket.price_cents, locale))
          }
        >
          {mode === "twint" ? t("reserveTwint") : t("reserve")}
        </button>
      </div>
    </section>
  );
}
