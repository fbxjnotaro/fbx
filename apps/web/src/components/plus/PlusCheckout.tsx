"use client";

import { useLocale, useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Link, useRouter } from "@/i18n/navigation";
import { CoreApiError } from "@/lib/core-api";
import { formatPrice } from "@/lib/plus/format";
import { startCheckout } from "@/lib/plus/plus-api";
import { usePlusOffers } from "@/lib/plus/use-plus-offers";
import { usePlusZone, zoneQuery } from "@/lib/plus/use-plus-zone";
import { CardForm } from "./CardForm";
import styles from "./plus.module.css";

const CONFIRMING = "/plus?confirming=1";

export function PlusCheckout() {
  const t = useTranslations("plus.checkout");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const router = useRouter();
  const params = useSearchParams();
  const plan = params.get("plan");
  const { zone } = usePlusZone(true, params, locale);
  const { data, failed, retry } = usePlusOffers(true, true, zone?.center ?? null);
  const [closed, setClosed] = useState(false);

  const price = data?.offers.prices.find((item) => item.interval === plan);
  const hasPlan = data?.mine?.interval != null;
  const leave = data === null ? null : hasPlan ? "/plus" : price ? null : "/pricing";

  useEffect(() => {
    if (leave) {
      router.replace(leave);
    }
  }, [leave, router]);

  if (failed) {
    return (
      <div className={styles.panel} role="alert">
        <p>{tPlus("loadFailed")}</p>
        <button type="button" className={styles.button} onClick={retry}>
          {tPlus("retry")}
        </button>
      </div>
    );
  }
  if (!data || !price || leave) {
    return (
      <p className={styles.panel} role="status">
        {t("loading")}
      </p>
    );
  }

  const { offers } = data;
  const pricesPath = zone ? `/pricing?${zoneQuery(zone.center)}` : "/pricing";
  if (!offers.publishable_key || !offers.sale_open || closed) {
    return (
      <div className={styles.panel} role="status">
        <p>
          {offers.publishable_key
            ? t("closed", { count: offers.sale_count, minimum: offers.minimum_events })
            : tPlus("notOnSale")}
        </p>
        <Link href={pricesPath} className={styles.button}>
          {t("backToPrices")}
        </Link>
      </div>
    );
  }

  const amount = formatPrice(price.amount_cents, offers.currency, locale);

  function onStartFailed(error: unknown): string | null {
    if (error instanceof CoreApiError && error.message === "already_plus") {
      router.replace(CONFIRMING);
      return null;
    }
    if (error instanceof CoreApiError && error.message === "sale_closed") {
      setClosed(true);
      retry();
      return null;
    }
    return t("startFailed");
  }

  return (
    <>
      <section className={styles.panel} aria-labelledby="plus-order">
        <h2 id="plus-order" className={styles.panelTitle}>
          {t(`plan.${price.interval}`)}
        </h2>
        <p className={styles.amount}>
          {amount} <small>{tPlus(`per.${price.interval}`)}</small>
        </p>
        <p className={styles.muted}>{t(`renews.${price.interval}`, { amount })}</p>
        <p>
          {t("everywhere")}{" "}
          {offers.zone &&
            zone?.label &&
            tPlus.rich("zone.countIn", {
              count: offers.zone.count,
              place: zone.label,
              strong: (chunks) => <strong>{chunks}</strong>,
            })}
        </p>
      </section>
      <section className={styles.panel} aria-labelledby="plus-card">
        <h2 id="plus-card" className={styles.panelTitle}>
          {t("cardTitle")}
        </h2>
        <CardForm
          publishableKey={offers.publishable_key}
          source={{
            amountCents: price.amount_cents,
            currency: offers.currency,
            mode: "subscription",
            start: () => startCheckout(price.interval),
          }}
          submitLabel={t("pay", { amount })}
          returnPath={CONFIRMING}
          onConfirmed={() => router.replace(CONFIRMING)}
          onStartFailed={onStartFailed}
        >
          <Link href={`${pricesPath}${zone ? "&" : "?"}checkout=cancelled`} className={styles.button}>
            {t("cancel")}
          </Link>
        </CardForm>
        <p className={styles.muted}>
          {t.rich("terms", { link: (chunks) => <Link href="/terms">{chunks}</Link> })}
        </p>
      </section>
    </>
  );
}
