"use client";

import { useLocale, useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Link, useRouter } from "@/i18n/navigation";
import { CoreApiError } from "@/lib/core-api";
import { formatPrice } from "@/lib/plus/format";
import { parseTimeZone } from "@/lib/map-home/events-api";
import { fetchTicket, formatTicketDate, startOrder, type TicketPage } from "@/lib/tickets/tickets-api";
import { DateLeaf } from "@/components/map-home/EventRow";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import { CardForm } from "@/components/plus/CardForm";
import { PlaceReservation } from "./PlaceReservation";
import styles from "@/components/plus/plus.module.css";
import touchStyles from "./checkout.module.css";

const REFUSED = {
  price_changed: "priceChanged",
  sold_out: "soldOut",
  not_on_sale: "notOnSale",
  own_event: "ownEvent",
} as const;

export function TicketCheckout({ eventId }: { eventId: string }) {
  const t = useTranslations("tickets.checkout");
  const locale = useLocale();
  const touch = useTouchLayout();
  const router = useRouter();
  const params = useSearchParams();
  const [ticket, setTicket] = useState<TicketPage | null>(null);
  const [failed, setFailed] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const orderId = useRef<string | null>(null);

  function load() {
    fetchTicket(eventId).then(
      (page) => {
        setFailed(false);
        setTicket(page);
        if (page.order?.status === "paid") {
          router.replace(`/orders/${page.order.id}`);
        }
      },
      () => setFailed(true),
    );
  }

  useEffect(() => {
    load();
  }, [eventId]);

  useEffect(() => {
    if (params.get("redirect_status") === "succeeded" && ticket?.order) {
      router.replace(`/orders/${ticket.order.id}`);
    }
  }, [params, ticket, router]);

  if (failed) {
    return (
      <div className={styles.panel} role="alert">
        <p>{t("loadFailed")}</p>
        <button type="button" className={styles.button} onClick={load}>
          {t("retry")}
        </button>
      </div>
    );
  }
  if (!ticket) {
    return (
      <p className={styles.panel} role="status">
        {t("loading")}
      </p>
    );
  }

  const price = ticket.price_cents;
  const amount = price === null ? "" : formatPrice(price, ticket.currency, locale);
  const blocked = ticket.unavailable;
  const canPay =
    ticket.mode === "fbx" &&
    !blocked && price !== null && ticket.publishable_key && ticket.seller_account_id && ticket.order?.status !== "paid";

  function onStartFailed(error: unknown): string | null {
    if (!(error instanceof CoreApiError)) {
      return t("startFailed");
    }
    if (error.message === "already_bought" || error.message === "payment_processing") {
      fetchTicket(eventId).then(
        (page) => {
          if (page.order) {
            router.replace(`/orders/${page.order.id}`);
          } else {
            load();
          }
        },
        () => load(),
      );
      return null;
    }
    if (
      error.message === "price_changed" ||
      error.message === "sold_out" ||
      error.message === "not_on_sale"
    ) {
      setNotice(t(error.message === "price_changed" ? "priceChanged" : error.message === "sold_out" ? "soldOut" : "notOnSale"));
      load();
      return null;
    }
    if (error.message === "own_event") {
      setNotice(t("ownEvent"));
      return null;
    }
    return t("startFailed");
  }

  return (
    <>
      <section className={styles.panel}>
        <div className={touchStyles.event}>
          {touch && (
            <DateLeaf
              date={new Date(ticket.event.starts_at)}
              timeZone={parseTimeZone(ticket.event.timezone)}
            />
          )}
          <div>
            <h2 className={styles.panelTitle}>{ticket.event.name}</h2>
            <p>{formatTicketDate(ticket.event, locale)}</p>
            {ticket.event.location && <p>{ticket.event.location}</p>}
            {ticket.seller_name && <p>{t("soldBy", { seller: ticket.seller_name })}</p>}
          </div>
        </div>
        {!!price && (
          <p className={`${styles.amount} ${touchStyles.total}`}>
            <span>{t("total")}</span> {amount}
          </p>
        )}
        {ticket.vat_rate_bps ? (
          <p className={styles.muted}>{t("vatIncluded", { rate: ticket.vat_rate_bps / 100 })}</p>
        ) : null}
        {notice && (
          <p className={styles.problem} role="alert">
            {notice}
          </p>
        )}
        {blocked && !ticket.reservation && (
          <p className={styles.problem} role="status">
            {blocked === "sold_out" ? t("soldOut") : blocked === "own_event" ? t("ownEvent") : t("notOnSale")}
          </p>
        )}
      </section>
      {(ticket.reservation || ticket.mode === "twint" || ticket.mode === "on_site") && (
        <PlaceReservation
          ticket={ticket}
          onChanged={() => {
            setNotice(null);
            load();
          }}
          onRefused={(reason) => {
            setNotice(t(REFUSED[reason]));
            load();
          }}
        />
      )}
      {canPay && (
        <section className={styles.panel} aria-labelledby="ticket-card">
          <h2 id="ticket-card" className={styles.panelTitle}>
            {t("cardTitle")}
          </h2>
          <CardForm
            publishableKey={ticket.publishable_key}
            source={{
              amountCents: price,
              currency: ticket.currency,
              mode: "payment",
              onBehalfOf: ticket.seller_account_id ?? undefined,
              start: async () => {
                const started = await startOrder(eventId, price, locale);
                orderId.current = started.order_id;
                return started.client_secret;
              },
            }}
            submitLabel={t("pay", { amount })}
            returnPath={`/tickets/${eventId}`}
            onConfirmed={() => {
              if (orderId.current) {
                router.replace(`/orders/${orderId.current}`);
              } else {
                load();
              }
            }}
            onStartFailed={onStartFailed}
          />
        </section>
      )}
      <Link href="/explore" className={`${styles.button} ${touchStyles.back}`}>
        {t("back")}
      </Link>
    </>
  );
}
