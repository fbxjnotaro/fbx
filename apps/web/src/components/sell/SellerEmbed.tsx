"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import plusStyles from "@/components/plus/plus.module.css";
import { useSeller } from "./SellerArea";

const SLOW_MS = 20_000;

/** One Stripe component inside our page. */
export function SellerEmbed({
  component,
  onExit,
}: {
  component:
    | "account-onboarding"
    | "account-management"
    | "notification-banner"
    | "payments"
    | "payouts";
  onExit?: () => void;
}) {
  const t = useTranslations("sell");
  const { connect } = useSeller();
  const host = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");

  useEffect(() => {
    const element = connect.create(component);
    element.setOnLoaderStart(() => setState("ready"));
    element.setOnLoadError(() => setState("failed"));
    if (onExit && "setOnExit" in element) {
      element.setOnExit(onExit);
    }
    host.current?.append(element);
    // Stripe reports nothing when its script is blocked.
    const timer = window.setTimeout(
      () => setState((now) => (now === "loading" ? "failed" : now)),
      SLOW_MS,
    );
    return () => {
      window.clearTimeout(timer);
      element.remove();
    };
  }, [connect, component, onExit]);

  return (
    <>
      {state === "loading" && (
        <p className={plusStyles.muted} role="status">
          {t("loading")}
        </p>
      )}
      {state === "failed" && (
        <div className={plusStyles.problem} role="alert">
          <p>{t("embedFailed")}</p>
          {/* The Stripe script loads once per page, so only a new page tries it again. */}
          <button
            type="button"
            className={plusStyles.button}
            onClick={() => window.location.reload()}
          >
            {t("retry")}
          </button>
        </div>
      )}
      <div ref={host} hidden={state === "failed"} />
    </>
  );
}
