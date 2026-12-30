"use client";

import { loadConnectAndInitialize, type StripeConnectInstance } from "@stripe/connect-js/pure";
import { useLocale, useTranslations } from "next-intl";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import plusStyles from "@/components/plus/plus.module.css";
import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { CoreApiError } from "@/lib/core-api";
import {
  fetchAccountSession,
  fetchMySeller,
  isActive,
  needsDetails,
  type MySeller,
  type SellerAccount,
} from "@/lib/sell/seller-api";
import {
  fetchSecondFactor,
  isSecondFactorRequired,
  type SecondFactor,
} from "@/lib/sell/second-factor-api";
import { STRIPE_BORDER_RADIUS, STRIPE_COLORS } from "@/lib/stripe-appearance";
import styles from "./sell.module.css";
import { SecondFactorPrompt } from "./SecondFactor";
import { SellerStart } from "./SellerStart";

type Seller = {
  account: SellerAccount;
  /** Null until this browser has given a second factor. */
  connect: StripeConnectInstance | null;
  reload: () => void;
  secondFactor: SecondFactor;
  reloadSecondFactor: () => void;
};

const SellerContext = createContext<Seller | null>(null);

export function useSeller(): Seller {
  const seller = useContext(SellerContext);
  if (!seller) {
    throw new Error("useSeller needs SellerArea");
  }
  return seller;
}

/** Every seller page needs the account, so without one they all lead to the start form. */
export function SellerArea({ children }: { children: ReactNode }) {
  const t = useTranslations("sell");
  const locale = useLocale();
  const router = useRouter();
  const pathname = usePathname();
  const [mine, setMine] = useState<MySeller | null>(null);
  const [secondFactor, setSecondFactor] = useState<SecondFactor | null>(null);
  const [failed, setFailed] = useState<"loadFailed" | "unavailable" | null>(null);

  const reload = useCallback(() => {
    fetchMySeller().then(
      (answer) => {
        setMine(answer);
        setFailed(null);
      },
      (error: unknown) =>
        setFailed(
          error instanceof CoreApiError && error.message === "sellers_unavailable"
            ? "unavailable"
            : "loadFailed",
        ),
    );
  }, []);

  const reloadSecondFactor = useCallback(() => {
    fetchSecondFactor().then(setSecondFactor, () => setFailed("loadFailed"));
  }, []);

  const loadAll = useCallback(() => {
    reload();
    reloadSecondFactor();
  }, [reload, reloadSecondFactor]);

  useEffect(loadAll, [loadAll]);

  const mustStart = mine !== null && mine.account === null && pathname !== "/sell";
  useEffect(() => {
    if (mustStart) {
      router.replace("/sell");
    }
  }, [mustStart, router]);

  if ((!mine || !secondFactor) && failed) {
    return (
      <div className={plusStyles.panel} role="alert">
        <p>{t(failed)}</p>
        <button type="button" className={plusStyles.button} onClick={loadAll}>
          {t("retry")}
        </button>
      </div>
    );
  }
  if (!mine || !secondFactor || mustStart) {
    return (
      <p className={plusStyles.panel} role="status">
        {t("loading")}
      </p>
    );
  }
  if (!mine.business || !mine.account) {
    return secondFactor.verified ? (
      <SellerStart
        business={mine.business}
        onStarted={setMine}
        onLocked={reloadSecondFactor}
      />
    ) : (
      <section className={plusStyles.panel}>
        <SecondFactorPrompt enabled={secondFactor.enabled} onChange={reloadSecondFactor} />
      </section>
    );
  }
  return (
    <ConnectedArea
      key={`${mine.business.id}-${locale}`}
      publishableKey={mine.publishable_key}
      businessId={mine.business.id}
      account={mine.account}
      reload={reload}
      secondFactor={secondFactor}
      reloadSecondFactor={reloadSecondFactor}
    >
      {children}
    </ConnectedArea>
  );
}

function ConnectedArea({
  publishableKey,
  businessId,
  account,
  reload,
  secondFactor,
  reloadSecondFactor,
  children,
}: {
  publishableKey: string;
  businessId: string;
  account: SellerAccount;
  reload: () => void;
  secondFactor: SecondFactor;
  reloadSecondFactor: () => void;
  children: ReactNode;
}) {
  const t = useTranslations("sell");
  const locale = useLocale();
  const pathname = usePathname();
  const { verified } = secondFactor;
  const connect = useMemo(
    () =>
      verified
        ? loadConnectAndInitialize({
            publishableKey,
            // Stripe calls this again whenever the session runs out.
            fetchClientSecret: () =>
              fetchAccountSession(businessId).catch((error: unknown) => {
                if (isSecondFactorRequired(error)) {
                  reloadSecondFactor();
                }
                throw error;
              }),
            locale: locale === "en" ? "en-GB" : `${locale}-${locale.toUpperCase()}`,
            appearance: {
              variables: {
                colorPrimary: STRIPE_COLORS.primary,
                colorText: STRIPE_COLORS.text,
                colorSecondaryText: STRIPE_COLORS.secondaryText,
                colorDanger: STRIPE_COLORS.danger,
                borderRadius: STRIPE_BORDER_RADIUS,
              },
            },
          })
        : null,
    [verified, publishableKey, businessId, locale, reloadSecondFactor],
  );

  const tabs = [
    ...(isActive(account) && !needsDetails(account)
      ? []
      : [{ href: "/sell", label: t("tabs.details") }]),
    { href: "/sell/status", label: t("tabs.status") },
    { href: "/sell/tax", label: t("tabs.tax") },
    { href: "/sell/payments", label: t("tabs.payments") },
    { href: "/sell/payouts", label: t("tabs.payouts") },
  ];

  return (
    <SellerContext.Provider value={{ account, connect, reload, secondFactor, reloadSecondFactor }}>
      <nav className={styles.tabs} aria-label={t("title")}>
        {tabs.map((tab) => (
          <Link
            key={tab.href}
            href={tab.href}
            className={styles.tab}
            aria-current={pathname === tab.href ? "page" : undefined}
          >
            {tab.label}
          </Link>
        ))}
      </nav>
      {children}
    </SellerContext.Provider>
  );
}
