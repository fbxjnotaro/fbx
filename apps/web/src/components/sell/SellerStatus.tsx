"use client";

import { useTranslations } from "next-intl";
import { useEffect } from "react";
import plusStyles from "@/components/plus/plus.module.css";
import { Link } from "@/i18n/navigation";
import { isActive, needsDetails } from "@/lib/sell/seller-api";
import { SecondFactorPrompt, SecondFactorSettings } from "./SecondFactor";
import { useSeller } from "./SellerArea";
import { SellerEmbed } from "./SellerEmbed";
import styles from "./sell.module.css";

const POLL_MS = 5000;

export function SellerStatus() {
  const t = useTranslations("sell.status");
  const { account, connect, reload, secondFactor, reloadSecondFactor } = useSeller();
  const active = isActive(account);
  const missing = needsDetails(account);

  // Only Stripe's webhook changes the status, so the page asks Core until it arrives.
  useEffect(() => {
    if (active) {
      return;
    }
    const timer = window.setInterval(reload, POLL_MS);
    return () => window.clearInterval(timer);
  }, [active, reload]);

  return (
    <>
      <section className={plusStyles.panel} aria-labelledby="seller-status">
        <h2 id="seller-status" className={plusStyles.panelTitle}>
          {t("title")}
        </h2>
        <p role="status">{active ? t("ready") : missing ? t("incomplete") : t("checking")}</p>
        <dl className={styles.states}>
          <dt>{t("cardPayments")}</dt>
          <dd>{t(`state.${account.card_payments_status}`)}</dd>
          <dt>{t("transfers")}</dt>
          <dd>{t(`state.${account.transfers_status}`)}</dd>
          <dt>{t("requirements")}</dt>
          <dd>{t(`due.${account.requirements_status ?? "none"}`)}</dd>
        </dl>
        {missing && (
          <div className={plusStyles.actions}>
            <Link href="/sell" className={`${plusStyles.button} ${plusStyles.primary}`}>
              {t("complete")}
            </Link>
          </div>
        )}
      </section>
      {connect ? (
        <>
          <section className={plusStyles.panel} aria-labelledby="seller-account">
            <h2 id="seller-account" className={plusStyles.panelTitle}>
              {t("accountTitle")}
            </h2>
            <SellerEmbed component="notification-banner" />
            <SellerEmbed component="account-management" />
          </section>
          <SecondFactorSettings factor={secondFactor} onChange={reloadSecondFactor} />
        </>
      ) : (
        <section className={plusStyles.panel}>
          <SecondFactorPrompt enabled={secondFactor.enabled} onChange={reloadSecondFactor} />
        </section>
      )}
    </>
  );
}
