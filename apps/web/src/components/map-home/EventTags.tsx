"use client";

import { useLocale, useTranslations } from "next-intl";
import { formatPaidPrice } from "@/lib/map-home/format";
import type { DiscoveryEvent } from "@/lib/map-home/types";
import styles from "./map-home.module.css";

export function EventTags({ event }: { event: DiscoveryEvent }) {
  const t = useTranslations("mapHome.benefits");
  const locale = useLocale();
  const { price } = event;
  return (
    <div className={styles.tags}>
      {price.kind === "free" && <span className={styles.tag}>{t("freeEntry")}</span>}
      {price.kind === "paid" && <span className={styles.tag}>{formatPaidPrice(price, locale)}</span>}
      {event.perks.map((perk) => (
        <span key={perk} className={`${styles.tag} ${styles.tagPerk}`}>
          {t(perk)}
        </span>
      ))}
    </div>
  );
}
