"use client";

import { useLocale, useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { useEffect, useId, useState } from "react";
import { AddressInvite } from "@/components/map-home/AddressInvite";
import { MapHomeDialog } from "@/components/map-home/MapHomeDialog";
import { Link, useRouter } from "@/i18n/navigation";
import { homeArea, useProfile } from "@/lib/map-home/use-profile";
import { formatDay, formatPrice } from "@/lib/plus/format";
import {
  cancelPlus,
  fetchCard,
  fetchMyPlus,
  resumePlus,
  saveCard,
  startCardChange,
  type Card,
  type CardIntent,
  type MyPlus,
  type PlusOffers,
} from "@/lib/plus/plus-api";
import { usePlusOffers } from "@/lib/plus/use-plus-offers";
import { CardForm } from "./CardForm";
import styles from "./plus.module.css";

export function PlusManager() {
  const t = useTranslations("plus");
  const router = useRouter();
  const confirming = useSearchParams().get("confirming") !== null;
  const { data, failed, retry } = usePlusOffers(true, true, null);
  const mine = data?.mine ?? null;
  const waiting = confirming && mine !== null && !mine.active;
  const withoutPlan = mine !== null && mine.interval === null && !confirming;

  useEffect(() => {
    if (withoutPlan) {
      router.replace("/pricing");
    }
  }, [withoutPlan, router]);

  if (failed) {
    return (
      <div className={styles.panel} role="alert">
        <p>{t("loadFailed")}</p>
        <button type="button" className={styles.button} onClick={retry}>
          {t("retry")}
        </button>
      </div>
    );
  }
  if (waiting) {
    return <Confirming onActive={retry} />;
  }
  if (!data || !mine || withoutPlan) {
    return (
      <p className={styles.panel} role="status">
        {t("manage.loading")}
      </p>
    );
  }
  return <Subscription key={mine.interval} loaded={mine} offers={data.offers} paid={confirming} />;
}

const POLL_MS = 2000;
const SLOW_AFTER = 20;

/** Only Stripe's webhook activates Plus, so the page asks Core until it arrives. */
function Confirming({ onActive }: { onActive: () => void }) {
  const t = useTranslations("plus.confirming");
  const [checks, setChecks] = useState(0);
  const slow = checks >= SLOW_AFTER;

  useEffect(() => {
    let live = true;
    const timer = window.setTimeout(
      () => {
        fetchMyPlus().then(
          (mine) => {
            if (!live) {
              return;
            }
            if (mine.active) {
              onActive();
            } else {
              setChecks((count) => count + 1);
            }
          },
          () => live && setChecks((count) => count + 1),
        );
      },
      slow ? POLL_MS * 5 : POLL_MS,
    );
    return () => {
      live = false;
      window.clearTimeout(timer);
    };
  }, [checks, slow, onActive]);

  return (
    <div className={styles.panel} role="status">
      <h2 className={styles.panelTitle}>{t("title")}</h2>
      <p>{slow ? t("slow") : t("body")}</p>
    </div>
  );
}

function Subscription({
  loaded,
  offers,
  paid,
}: {
  loaded: MyPlus;
  offers: PlusOffers;
  paid: boolean;
}) {
  const t = useTranslations("plus.manage");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const titleId = useId();
  const [mine, setMine] = useState(loaded);
  const [asking, setAsking] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);

  async function change(request: () => Promise<MyPlus>) {
    setSaving(true);
    setSaveFailed(false);
    try {
      setMine(await request());
    } catch {
      setSaveFailed(true);
    } finally {
      setSaving(false);
      setAsking(false);
    }
  }

  if (!mine.active && !mine.payment_failed) {
    return (
      <div className={styles.panel} role="status">
        <p>{t("ended")}</p>
        <Link href="/pricing" className={styles.button}>
          {t("seePrices")}
        </Link>
      </div>
    );
  }

  const price = offers.prices.find((item) => item.interval === mine.interval);
  const day = mine.current_period_end ? formatDay(mine.current_period_end, locale) : "";
  const amount = price ? formatPrice(price.amount_cents, offers.currency, locale) : "";
  return (
    <>
      {paid && mine.active && !mine.cancel_at_period_end && (
        <p className={styles.success} role="status">
          {t("welcome")}{" "}
          <Link href="/explore">{t("openMap")}</Link>
        </p>
      )}
      <section className={styles.panel} aria-labelledby={`${titleId}-plan`}>
        <h2 id={`${titleId}-plan`} className={styles.panelTitle}>
          {mine.interval && tPlus(`checkout.plan.${mine.interval}`)}
        </h2>
        {mine.payment_failed ? (
          <p className={styles.problem} role="alert">
            {t("unpaid")}
          </p>
        ) : (
          <p>
            {mine.cancel_at_period_end ? t("endsOn", { day }) : t("renewsOn", { day, amount })}
          </p>
        )}
        {saveFailed && (
          <p className={styles.problem} role="alert">
            {t("saveFailed")}
          </p>
        )}
        <div className={styles.actions}>
          {mine.cancel_at_period_end ? (
            <button
              type="button"
              className={`${styles.button} ${styles.primary}`}
              disabled={saving}
              onClick={() => void change(resumePlus)}
            >
              {t("resume")}
            </button>
          ) : (
            <button
              type="button"
              className={styles.button}
              disabled={saving}
              onClick={() => setAsking(true)}
            >
              {t("cancel")}
            </button>
          )}
        </div>
      </section>
      <CardSection offers={offers} unpaid={mine.payment_failed} />
      {mine.active && <NewEventEmails />}
      <MapHomeDialog
        open={asking}
        onClose={() => setAsking(false)}
        labelledBy={`${titleId}-cancel`}
      >
        <h2 id={`${titleId}-cancel`} className={styles.panelTitle}>
          {t("cancelTitle")}
        </h2>
        <p>{mine.payment_failed ? t("cancelUnpaid") : t("cancelBody", { day })}</p>
        <div className={styles.actions}>
          <button type="button" className={styles.button} onClick={() => setAsking(false)}>
            {t("keep")}
          </button>
          <button
            type="button"
            className={`${styles.button} ${styles.primary}`}
            disabled={saving}
            onClick={() => void change(cancelPlus)}
          >
            {t("confirmCancel")}
          </button>
        </div>
      </MapHomeDialog>
    </>
  );
}

function CardSection({ offers, unpaid }: { offers: PlusOffers; unpaid: boolean }) {
  const t = useTranslations("plus.manage");
  const router = useRouter();
  const titleId = useId();
  const [card, setCard] = useState<Card | "loading" | "failed">("loading");
  const [saved, setSaved] = useState(0);
  const [form, setForm] = useState<CardIntent | "opening" | "failed" | null>(null);

  useEffect(() => {
    let live = true;
    fetchCard().then(
      (found) => live && setCard(found),
      () => live && setCard("failed"),
    );
    return () => {
      live = false;
    };
  }, [saved]);

  async function open() {
    setForm("opening");
    setForm(await startCardChange().catch(() => "failed" as const));
  }

  async function onConfirmed(intent: CardIntent, id: string) {
    if (intent.intent === "payment") {
      router.replace("/plus?confirming=1");
      return;
    }
    try {
      await saveCard(id);
      setForm(null);
      setSaved((count) => count + 1);
    } catch {
      setForm("failed");
    }
  }

  const editing = form !== null && typeof form === "object" ? form : null;
  return (
    <section className={styles.panel} aria-labelledby={titleId}>
      <h2 id={titleId} className={styles.panelTitle}>
        {t("cardTitle")}
      </h2>
      <p role="status">
        {card === "loading"
          ? t("cardLoading")
          : card === "failed" || !card.last4
            ? t("cardUnknown")
            : t("card", {
                brand: (card.brand ?? "").toUpperCase(),
                last4: card.last4,
                month: String(card.exp_month).padStart(2, "0"),
                year: String(card.exp_year),
              })}
        {saved > 0 && ` · ${t("cardSaved")}`}
      </p>
      {form === "failed" && (
        <p className={styles.problem} role="alert">
          {t("cardFailed")}
        </p>
      )}
      {editing && offers.publishable_key ? (
        <CardForm
          key={editing.client_secret}
          publishableKey={offers.publishable_key}
          source={editing}
          submitLabel={editing.intent === "payment" ? t("payNow") : t("saveCard")}
          returnPath={editing.intent === "payment" ? "/plus?confirming=1" : "/plus"}
          onConfirmed={(id) => void onConfirmed(editing, id)}
        >
          <button type="button" className={styles.button} onClick={() => setForm(null)}>
            {t("closeCard")}
          </button>
        </CardForm>
      ) : (
        <div className={styles.actions}>
          <button
            type="button"
            className={`${styles.button} ${unpaid ? styles.primary : ""}`}
            disabled={form === "opening"}
            onClick={() => void open()}
          >
            {unpaid ? t("payUnpaid") : t("changeCard")}
          </button>
        </div>
      )}
    </section>
  );
}

function NewEventEmails() {
  const t = useTranslations("plus.manage");
  const titleId = useId();
  const profile = useProfile(true);
  const [editing, setEditing] = useState(false);
  const [removal, setRemoval] = useState<"idle" | "saving" | "failed">("idle");
  const address = homeArea(profile.state)?.label;

  async function removeAddress() {
    setRemoval("saving");
    setRemoval((await profile.saveAddress("")) === "saved" ? "idle" : "failed");
  }

  if (profile.state.status === "loading") {
    return null;
  }
  return (
    <section className={styles.panel} aria-labelledby={titleId}>
      <h2 id={titleId} className={styles.panelTitle}>
        {t("emailsTitle")}
      </h2>
      <p role="status">{address ? t("emailsAround", { address }) : t("emailsNoAddress")}</p>
      {removal === "failed" && (
        <p className={styles.problem} role="alert">
          {t("saveFailed")}
        </p>
      )}
      <div className={styles.actions}>
        <button type="button" className={styles.button} onClick={() => setEditing(true)}>
          {address ? t("changeAddress") : t("addAddress")}
        </button>
        {address && (
          <button
            type="button"
            className={styles.button}
            disabled={removal === "saving"}
            onClick={() => void removeAddress()}
          >
            {t("removeAddress")}
          </button>
        )}
      </div>
      <AddressInvite
        open={editing}
        body={t("addressBody")}
        onClose={() => setEditing(false)}
        onSave={profile.saveAddress}
      />
    </section>
  );
}
