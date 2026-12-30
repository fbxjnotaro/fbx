"use client";

import type { Stripe, StripeElements, StripeError, StripePaymentElement } from "@stripe/stripe-js";
import { loadStripe } from "@stripe/stripe-js/pure";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import type { CardIntent } from "@/lib/plus/plus-api";
import { STRIPE_BORDER_RADIUS, STRIPE_COLORS } from "@/lib/stripe-appearance";
import styles from "./plus.module.css";

/**
 * A first payment is created only when the form is sent, so opening the page starts no
 * subscription. A card change already has its intent.
 */
type CardFormSource =
  | {
      amountCents: number;
      currency: string;
      start: () => Promise<string>;
      mode?: "subscription" | "payment";
      onBehalfOf?: string;
    }
  | CardIntent;

const APPEARANCE = {
  variables: {
    colorPrimary: STRIPE_COLORS.primary,
    colorText: STRIPE_COLORS.text,
    colorTextSecondary: STRIPE_COLORS.secondaryText,
    colorDanger: STRIPE_COLORS.danger,
    borderRadius: STRIPE_BORDER_RADIUS,
  },
};

/** The browser never reached Stripe. Anything else is Stripe refusing, such as a wrong key. */
function isUnreachable(error: Error | StripeError): boolean {
  return "type" in error
    ? error.type === "api_connection_error"
    : /^(Failed to load Stripe\.js|Stripe\.js not available)/.test(error.message);
}

/** Card fields inside our page. Only cards and no wallets, so nothing sends the customer elsewhere. */
export function CardForm({
  publishableKey,
  source,
  submitLabel,
  returnPath,
  onConfirmed,
  onStartFailed,
  children,
}: {
  publishableKey: string;
  source: CardFormSource;
  submitLabel: string;
  returnPath: string;
  onConfirmed: (intentId: string) => void;
  /** Core refused to start the payment. Returns the text to show. */
  onStartFailed?: (error: unknown) => string | null;
  children?: ReactNode;
}) {
  const t = useTranslations("plus.card");
  const locale = useLocale();
  const host = useRef<HTMLDivElement>(null);
  const form = useRef<{ stripe: Stripe; elements: StripeElements } | null>(null);
  const [fields, setFields] = useState<"loading" | "ready" | "failed">("loading");
  /** What Stripe said when it refused to open the fields. Null when it was not reached. */
  const [refusal, setRefusal] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const existing = "client_secret" in source ? source : null;
  const secret = existing?.client_secret;
  const amount = "amountCents" in source ? source.amountCents : 0;
  const currency = "currency" in source ? source.currency.toLowerCase() : "";
  const mode = "amountCents" in source ? (source.mode ?? "subscription") : "subscription";
  const onBehalfOf = "amountCents" in source ? source.onBehalfOf : undefined;

  useEffect(() => {
    let live = true;
    let element: StripePaymentElement | undefined;
    function onLoadFailed(problem: Error | StripeError) {
      console.error("Stripe card form did not load:", problem);
      if (live) {
        setRefusal(isUnreachable(problem) ? null : (problem.message ?? "unknown error"));
        setFields("failed");
      }
    }
    const common = { appearance: APPEARANCE, locale: locale as "en" };
    loadStripe(publishableKey)
      .then((stripe) => {
        if (!live || !stripe || !host.current) {
          return;
        }
        const elements = secret
          ? stripe.elements({ ...common, clientSecret: secret })
          : stripe.elements({
              ...common,
              mode,
              amount,
              currency,
              paymentMethodTypes: ["card"],
              ...(onBehalfOf ? { onBehalfOf } : {}),
            });
        element = elements.create("payment", {
          wallets: { applePay: "never", googlePay: "never", link: "never" },
        });
        element.on("ready", () => setFields("ready"));
        element.on("loaderror", (event) => onLoadFailed(event.error));
        element.mount(host.current);
        form.current = { stripe, elements };
      })
      .catch(onLoadFailed);
    return () => {
      live = false;
      form.current = null;
      element?.destroy();
    };
  }, [publishableKey, secret, amount, currency, locale, attempt, mode, onBehalfOf]);

  async function confirm({ stripe, elements }: { stripe: Stripe; elements: StripeElements }) {
    const checked = await elements.submit();
    if (checked.error) {
      return checked.error.message ?? t("failed");
    }
    let started: string | undefined;
    if ("start" in source) {
      try {
        started = await source.start();
      } catch (startError) {
        return onStartFailed ? onStartFailed(startError) : t("failed");
      }
    }
    const request = {
      elements,
      confirmParams: { return_url: `${window.location.origin}${returnPath}` },
      redirect: "if_required" as const,
      ...(started && { clientSecret: started }),
    };
    if (existing?.intent === "setup") {
      const result = await stripe.confirmSetup(request);
      if (result.error) {
        return result.error.message ?? t("failed");
      }
      onConfirmed(result.setupIntent.id);
      return null;
    }
    const result = await stripe.confirmPayment(request);
    if (result.error) {
      return result.error.message ?? t("failed");
    }
    onConfirmed(result.paymentIntent.id);
    return null;
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!form.current || sending) {
      return;
    }
    setSending(true);
    setError(null);
    const problem = await confirm(form.current).catch(() => t("failed"));
    setError(problem);
    setSending(false);
  }

  return (
    <form onSubmit={(event) => void onSubmit(event)}>
      {fields === "loading" && (
        <p className={styles.muted} role="status">
          {t("loading")}
        </p>
      )}
      {fields === "failed" && (
        <div className={styles.problem} role="alert">
          <p>{refusal ? t("refused") : t("blocked")}</p>
          {refusal && <p lang="en">Stripe: {refusal}</p>}
          <button
            type="button"
            className={styles.button}
            onClick={() => {
              setFields("loading");
              setAttempt((value) => value + 1);
            }}
          >
            {t("retry")}
          </button>
        </div>
      )}
      <div ref={host} hidden={fields === "failed"} />
      {error && (
        <p className={styles.problem} role="alert">
          {error}
        </p>
      )}
      <div className={styles.actions}>
        <button
          type="submit"
          className={`${styles.button} ${styles.primary}`}
          disabled={fields !== "ready" || sending}
        >
          {sending ? t("sending") : submitLabel}
        </button>
        {children}
      </div>
    </form>
  );
}
