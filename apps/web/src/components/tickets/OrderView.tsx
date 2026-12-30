"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Link } from "@/i18n/navigation";
import { CoreApiError } from "@/lib/core-api";
import { formatPrice } from "@/lib/plus/format";
import { fetchOrder, formatTicketDate, type TicketOrder } from "@/lib/tickets/tickets-api";
import styles from "@/components/plus/plus.module.css";

const POLL_MS = 2000;
const SLOW_AFTER = 20;

export function OrderView({ orderId }: { orderId: string }) {
  const t = useTranslations("tickets.order");
  const locale = useLocale();
  const [order, setOrder] = useState<TicketOrder | null>(null);
  const [failed, setFailed] = useState<"load" | "missing" | null>(null);
  const [checks, setChecks] = useState(0);

  function load() {
    fetchOrder(orderId).then(
      (next) => {
        setFailed(null);
        setOrder(next);
      },
      (error: unknown) => {
        setFailed(error instanceof CoreApiError && error.status === 404 ? "missing" : "load");
      },
    );
  }

  useEffect(() => {
    load();
  }, [orderId]);

  useEffect(() => {
    if (!order || order.status !== "pending") {
      return;
    }
    const timer = window.setTimeout(
      () => {
        fetchOrder(orderId).then(
          (next) => {
            setOrder(next);
            if (next.status === "pending") {
              setChecks((count) => count + 1);
            }
          },
          () => setChecks((count) => count + 1),
        );
      },
      checks >= SLOW_AFTER ? POLL_MS * 5 : POLL_MS,
    );
    return () => window.clearTimeout(timer);
  }, [order, orderId, checks]);

  if (failed === "missing") {
    return (
      <div className={styles.panel} role="alert">
        <p>{t("notFound")}</p>
      </div>
    );
  }
  if (failed === "load") {
    return (
      <div className={styles.panel} role="alert">
        <p>{t("loadFailed")}</p>
        <button type="button" className={styles.button} onClick={load}>
          {t("retry")}
        </button>
      </div>
    );
  }
  if (!order) {
    return (
      <p className={styles.panel} role="status">
        {t("loading")}
      </p>
    );
  }

  const amount = formatPrice(order.amount_cents, order.currency, locale);
  const event = order.event;

  if (order.status === "pending") {
    return (
      <div className={styles.panel} role="status">
        <h2 className={styles.panelTitle}>{t("confirming")}</h2>
        <p>{checks >= SLOW_AFTER ? t("slow") : t("confirmingBody")}</p>
        {event && (
          <Link href={`/tickets/${event.id}`} className={styles.button}>
            {t("backToCheckout")}
          </Link>
        )}
      </div>
    );
  }

  if (order.status === "refunded") {
    return (
      <div className={styles.panel}>
        <p>{t("refunded")}</p>
      </div>
    );
  }

  if (order.status === "canceled") {
    return (
      <div className={styles.panel}>
        <p>{t("canceled")}</p>
        {event && (
          <Link href={`/tickets/${event.id}`} className={styles.button}>
            {t("buyAgain")}
          </Link>
        )}
      </div>
    );
  }

  return (
    <section className={styles.panel}>
      <p>{t("paid")}</p>
      {event && (
        <>
          <p>
            {t("event")}: {event.name}
          </p>
          <p>
            {t("date")}: {formatTicketDate(event, locale)}
          </p>
          {event.location && (
            <p>
              {t("place")}: {event.location}
            </p>
          )}
        </>
      )}
      <p>
        {t("soldBy")}: {order.seller_name}
      </p>
      <p>
        {t("amount")}: {amount}
      </p>
      {order.vat_cents > 0 && (
        <p>
          {t("vat")}: {formatPrice(order.vat_cents, order.currency, locale)}
        </p>
      )}
      {order.invoice_number && (
        <p>
          {t("invoiceNumber")}: {order.invoice_number}
        </p>
      )}
      <a href={`/v1/orders/${order.id}/invoice.pdf`} className={styles.button}>
        {t("invoice")}
      </a>
    </section>
  );
}
