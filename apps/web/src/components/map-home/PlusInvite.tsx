"use client";

import { useLocale, useTranslations } from "next-intl";
import { useId } from "react";
import { Link } from "@/i18n/navigation";
import { formatPrice } from "@/lib/plus/format";
import type { PlusData } from "@/lib/plus/use-plus-offers";
import { MapHomeDialog } from "./MapHomeDialog";
import styles from "./map-home.module.css";

/** Opened by a locked filter: says what fbx Plus adds and leads to the prices. */
export function PlusInvite({
  open,
  plus: { offers, mine },
  pricesHref,
  onClose,
}: {
  open: boolean;
  plus: PlusData;
  pricesHref: string;
  onClose: () => void;
}) {
  const t = useTranslations("mapHome.plusInvite");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const titleId = useId();
  // A plan that does not show offers is one whose payment failed.
  const unpaid = mine?.interval != null;
  const price = offers.prices
    .map(
      ({ interval, amount_cents }) =>
        `${formatPrice(amount_cents, offers.currency, locale)} ${tPlus(`per.${interval}`)}`,
    )
    .join(" · ");
  const closed = !offers.publishable_key
    ? tPlus("notOnSale")
    : !offers.sale_open
      ? tPlus("pricing.closed", { count: offers.sale_count, minimum: offers.minimum_events })
      : null;

  return (
    <MapHomeDialog open={open} onClose={onClose} labelledBy={titleId}>
      <h2 id={titleId} className={styles.dialogTitle}>
        {t("title")}
      </h2>
      <p>{unpaid ? tPlus("pricing.unpaid") : t("body")}</p>
      {!unpaid && <p className={styles.plusPrice}>{price}</p>}
      {!unpaid && closed && <p className={styles.notice}>{closed}</p>}
      <div className={styles.dialogFooter}>
        <button type="button" className={styles.chip} onClick={onClose}>
          {t("later")}
        </button>
        <Link
          href={unpaid ? "/plus" : pricesHref}
          className={`${styles.chip} ${styles.primary} ${styles.chipLink}`}
        >
          {unpaid ? tPlus("pricing.manage") : t("prices")}
        </Link>
      </div>
    </MapHomeDialog>
  );
}
