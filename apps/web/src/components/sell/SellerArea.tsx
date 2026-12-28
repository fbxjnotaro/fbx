"use client";

import { loadConnectAndInitialize, type StripeConnectInstance } from "@stripe/connect-js/pure";
import { useLocale, useTranslations } from "next-intl";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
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
import { STRIPE_BORDER_RADIUS, STRIPE_COLORS } from "@/lib/stripe-appearance";
import styles from "./sell.module.css";
import { SellerStart } from "./SellerStart";

type Seller = {
  account: SellerAccount;
  connect: StripeConnectInstance;
  reload: () => void;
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

  useEffect(reload, [reload]);

  const mustStart = mine !== null && mine.account === null && pathname !== "/sell";
  useEffect(() => {
    if (mustStart) {
      router.replace("/sell");
    }
  }, [mustStart, router]);

  if (!mine && failed) {
    return (
      <div className={plusStyles.panel} role="alert">
        <p>{t(failed)}</p>
        <button type="button" className={plusStyles.button} onClick={reload}>
          {t("retry")}
        </button>
      </div>
    );
  }
  if (!mine || mustStart) {
    return (
      <p className={plusStyles.panel} role="status">
        {t("loading")}
      </p>
    );
  }
  if (!mine.business || !mine.account) {
    return <SellerStart business={mine.business} onStarted={setMine} />;
  }
  return (
    <ConnectedArea
      key={`${mine.business.id}-${locale}`}
      publishableKey={mine.publishable_key}
      businessId={mine.business.id}
      account={mine.account}
      reload={reload}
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
  children,
}: {
  publishableKey: string;
  businessId: string;
  account: SellerAccount;
  reload: () => void;
  children: ReactNode;
}) {
  const t = useTranslations("sell");
  const locale = useLocale();
  const pathname = usePathname();
  const [connect] = useState(() =>
    loadConnectAndInitialize({
      publishableKey,
      // Stripe calls this again whenever the session runs out.
      fetchClientSecret: () => fetchAccountSession(businessId),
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
    }),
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
    <SellerContext.Provider value={{ account, connect, reload }}>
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
