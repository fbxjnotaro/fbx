"use client";

import { useLocale, useTranslations } from "next-intl";
import { useCallback, useEffect, useState } from "react";
import { Link } from "@/i18n/navigation";
import { formatDay, formatPrice } from "@/lib/plus/format";
import {
  cancelReservation,
  confirmReservation,
  fetchSales,
  type EventSales as Sales,
} from "@/lib/tickets/tickets-api";
import styles from "@/components/events/events.module.css";

/** For the organizer: who has a place, and who gets which money. */
export function EventSales({ eventId }: { eventId: string }) {
  const t = useTranslations("tickets.sales");
  const locale = useLocale();
  const [sales, setSales] = useState<Sales | null>(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(
    () =>
      fetchSales(eventId).then(
        (next) => {
          setFailed(false);
          setSales(next);
        },
        () => setFailed(true),
      ),
    [eventId],
  );

  useEffect(() => {
    void load();
  }, [load]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    try {
      await action();
    } catch {
      window.alert(t("failed"));
    }
    await load();
    setBusy(false);
  }

  const money = (cents: number | null, currency = "CHF") =>
    cents === null ? "–" : formatPrice(cents, currency, locale);

  return (
    <main className={styles.page}>
      <Link href="/events" className={styles.backLink}>
        ← {t("back")}
      </Link>
      <h1 className={styles.title}>{t("title")}</h1>
      {failed && (
        <div className={styles.banner} role="alert">
          <p>{t("loadFailed")}</p>
          <button type="button" className={styles.button} onClick={() => void load()}>
            {t("retry")}
          </button>
        </div>
      )}
      {!sales && !failed && (
        <p className={styles.state} role="status">
          {t("loading")}
        </p>
      )}
      {sales && (
        <>
          <p className={styles.subtitle}>{sales.event.name}</p>
          {sales.orders.length === 0 && sales.reservations.length === 0 && (
            <p className={styles.state}>
              {sales.event.mode === "external" ? t("external") : t("empty")}
            </p>
          )}
          {sales.orders.length > 0 && (
            <section className={`${styles.section} ${styles.spaced}`}>
              <h2 className={styles.sectionTitle}>{t("totals")}</h2>
              <dl className={styles.split}>
                <div>
                  <dt>{t("count")}</dt>
                  <dd>
                    {sales.sales.count}
                    {sales.places > 0 && ` / ${sales.places}`}
                  </dd>
                </div>
                <div>
                  <dt>{t("visitors")}</dt>
                  <dd>{money(sales.sales.visitors_cents)}</dd>
                </div>
                <div>
                  <dt>{t("commission")}</dt>
                  <dd>{money(sales.sales.commission_cents)}</dd>
                </div>
                <div>
                  <dt>{t("seller")}</dt>
                  <dd>{money(sales.sales.seller_cents)}</dd>
                </div>
              </dl>
              {sales.sales.payout_from && (
                <p className={styles.hint}>
                  {t("payoutFrom", { day: formatDay(sales.sales.payout_from, locale) })}
                </p>
              )}
              <div className={`${styles.tableWrap} ${styles.spaced}`}>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th scope="col">{t("name")}</th>
                      <th scope="col">{t("visitors")}</th>
                      <th scope="col">{t("commission")}</th>
                      <th scope="col">{t("seller")}</th>
                      <th scope="col">{t("status")}</th>
                      <th scope="col">{t("payout")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sales.orders.map((order) => (
                      <tr key={order.id}>
                        <td>{order.name || t("noName")}</td>
                        <td>{money(order.amount_cents)}</td>
                        <td>{money(order.commission_cents)}</td>
                        <td>{money(order.seller_cents)}</td>
                        <td>{t(`states.${order.status}`)}</td>
                        <td>
                          {t(
                            `payouts.${order.payout ?? (order.status === "refunded" ? "none" : "held")}`,
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
          {sales.reservations.length > 0 && (
            <section className={`${styles.section} ${styles.spaced}`}>
              <h2 className={styles.sectionTitle}>{t("reservations")}</h2>
              <div className={styles.tableWrap}>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th scope="col">{t("name")}</th>
                      <th scope="col">{t("code")}</th>
                      <th scope="col">{t("amount")}</th>
                      <th scope="col">{t("status")}</th>
                      <th scope="col">
                        <span className="sr-only">{t("actions")}</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {sales.reservations.map((place) => {
                      const name = place.name || t("noName");
                      return (
                        <tr key={place.id}>
                          <td>{name}</td>
                          <td>{place.code}</td>
                          <td>{money(place.amount_cents, place.currency)}</td>
                          <td>{t(`states.${place.status}`)}</td>
                          <td>
                            <div className={styles.rowActions}>
                              {place.status === "reserved" && !!place.amount_cents && (
                                <button
                                  type="button"
                                  className={`${styles.button} ${styles.primary}`}
                                  disabled={busy}
                                  onClick={() => void run(() => confirmReservation(place.id))}
                                >
                                  {t("confirm")}
                                </button>
                              )}
                              {place.status !== "canceled" && (
                                <button
                                  type="button"
                                  className={`${styles.button} ${styles.danger}`}
                                  disabled={busy}
                                  onClick={() => {
                                    if (window.confirm(t("confirmCancel", { name }))) {
                                      void run(() => cancelReservation(place.id));
                                    }
                                  }}
                                >
                                  {t("cancel")}
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </>
      )}
    </main>
  );
}
