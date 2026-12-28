"use client";

import { useLocale, useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { useId, useState, type FormEvent, type ReactNode } from "react";
import { useAuthState } from "@/hooks/use-auth-state";
import { Link } from "@/i18n/navigation";
import { geocodePlace } from "@/lib/map-home/location";
import type { SearchArea } from "@/lib/map-home/types";
import { formatPrice } from "@/lib/plus/format";
import type { Plan, PlusOffers } from "@/lib/plus/plus-api";
import { forgetReturn, rememberReturn } from "@/lib/plus/return-to";
import { usePlusOffers } from "@/lib/plus/use-plus-offers";
import { usePlusZone, zoneQuery } from "@/lib/plus/use-plus-zone";
import styles from "./pricing.module.css";

const FREE_POINTS = ["map", "count", "publish"] as const;
const PLUS_POINTS = ["which", "what", "alerts"] as const;

export function PricingPlans() {
  const t = useTranslations("plus.pricing");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const params = useSearchParams();
  const auth = useAuthState();
  const signedIn = auth.status === "signedIn";
  const { zone, setZone } = usePlusZone(signedIn, params, locale);
  const { data, failed, updating, retry } = usePlusOffers(
    auth.status !== "checking",
    signedIn,
    zone?.center ?? null,
  );

  if (failed) {
    return (
      <div className={styles.notice} role="alert">
        <p>{tPlus("loadFailed")}</p>
        <button type="button" className={styles.noticeButton} onClick={retry}>
          {tPlus("retry")}
        </button>
      </div>
    );
  }
  if (!data) {
    return <PricingLoading />;
  }

  const { offers, mine } = data;
  const hasPlan = mine?.interval != null;
  const counted = updating ? null : offers.zone;

  function planAction(plan: Plan): BoxAction {
    if (hasPlan) {
      return { href: "/plus", label: t("manage") };
    }
    if (!offers.publishable_key) {
      return { closed: tPlus("notOnSale") };
    }
    if (!offers.sale_open) {
      return { closed: t("closed", { count: offers.sale_count, minimum: offers.minimum_events }) };
    }
    const checkout = `/plus/checkout?plan=${plan}`;
    if (!signedIn) {
      return {
        href: "/signup",
        label: t(`choose.${plan}`),
        onStart: () => rememberReturn(checkout),
      };
    }
    return {
      href: zone ? `${checkout}&${zoneQuery(zone.center)}` : checkout,
      label: t(`choose.${plan}`),
    };
  }

  const amounts = Object.fromEntries(
    offers.prices.map((price) => [price.interval, price.amount_cents]),
  ) as Record<Plan, number>;
  const money = (cents: number) => formatPrice(cents, offers.currency, locale);
  const saving = new Intl.NumberFormat(locale, { style: "percent" }).format(
    1 - amounts.year / (amounts.month * 12),
  );

  return (
    <>
      <MapTotals totals={offers.totals} locale={locale} />
      {hasPlan ? (
        <p className={styles.notice} role="status">
          {mine?.active ? t("active") : t("unpaid")}
        </p>
      ) : (
        params.get("checkout") === "cancelled" && (
          <p className={styles.notice} role="status">
            {t("cancelled")}
          </p>
        )
      )}
      {signedIn && !hasPlan && (
        <ZoneCount zone={zone} counted={counted} locale={locale} onChange={setZone} />
      )}
      <ul className={styles.boxes}>
        <PlanBox
          title={t("free.title")}
          price={money(0)}
          note={t("free.note")}
          points={FREE_POINTS.map((point) => t(`free.points.${point}`))}
          action={
            signedIn
              ? { href: "/explore", label: t("free.openMap") }
              : { href: "/signup", label: t("free.start"), onStart: forgetReturn }
          }
        />
        <PlanBox
          title={t("month.title")}
          price={money(amounts.month)}
          per={tPlus("per.month")}
          note={t("month.note")}
          points={PLUS_POINTS.map((point) => t(`points.${point}`))}
          action={planAction("month")}
        />
        <PlanBox
          title={t("year.title")}
          price={money(amounts.year)}
          per={tPlus("per.year")}
          note={t("year.note", { monthly: money(amounts.year / 12), saving })}
          points={PLUS_POINTS.map((point) => t(`points.${point}`))}
          action={planAction("year")}
        />
      </ul>
      <p className={styles.small}>{t("small")}</p>
    </>
  );
}

function MapTotals({ totals, locale }: { totals: PlusOffers["totals"]; locale: string }) {
  const t = useTranslations("plus.totals");
  const number = new Intl.NumberFormat(locale);
  return (
    <section className={styles.totals} aria-label={t("label")}>
      <dl>
        {(["free_entry", "free_offer"] as const).map((kind) => (
          <div key={kind}>
            <dt>{t(kind, { count: totals[kind] })}</dt>
            <dd>{number.format(totals[kind])}</dd>
          </div>
        ))}
      </dl>
      <p>{t("note")}</p>
    </section>
  );
}

export function PricingLoading() {
  const t = useTranslations("plus.pricing");
  return (
    <div role="status" aria-label={t("loading")}>
      <div className={styles.boxes} aria-hidden="true">
        <div className={styles.skeleton} />
        <div className={styles.skeleton} />
        <div className={styles.skeleton} />
      </div>
    </div>
  );
}

type BoxAction = { href: string; label: string; onStart?: () => void } | { closed: string };

/** The link covers the whole box, so mouse, touch and keyboard all use the same one. */
function PlanBox({
  title,
  price,
  per,
  note,
  points,
  action,
}: {
  title: string;
  price: string;
  per?: string;
  note: string;
  points: string[];
  action: BoxAction;
}) {
  const titleId = useId();
  return (
    <li className={`${styles.box} ${"href" in action ? styles.boxOpen : ""}`}>
      <h2 id={titleId} className={styles.boxTitle}>
        {title}
      </h2>
      <p className={styles.price}>
        {price} {per && <small>{per}</small>}
      </p>
      <p className={styles.note}>{note}</p>
      <ul className={styles.points}>
        {points.map((point) => (
          <li key={point}>{point}</li>
        ))}
      </ul>
      {"href" in action ? (
        <Link
          href={action.href}
          className={styles.action}
          aria-describedby={titleId}
          onClick={action.onStart}
        >
          {action.label}
        </Link>
      ) : (
        <p className={styles.closed}>{action.closed}</p>
      )}
    </li>
  );
}

function ZoneCount({
  zone,
  counted,
  locale,
  onChange,
}: {
  zone: SearchArea | null;
  counted: PlusOffers["zone"];
  locale: string;
  onChange: (zone: SearchArea) => void;
}) {
  const t = useTranslations("plus.zone");
  const tPicker = useTranslations("mapHome.picker");
  const inputId = useId();
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState<"idle" | "searching" | "notFound" | "failed">("idle");
  const strong = (chunks: ReactNode) => <strong>{chunks}</strong>;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!query.trim() || search === "searching") {
      return;
    }
    setSearch("searching");
    const result = await geocodePlace(query.trim(), locale);
    if (result.status === "found") {
      onChange({ center: result.center, label: result.label, mode: "manual" });
      setQuery("");
      setSearch("idle");
    } else {
      setSearch(result.status);
    }
  }

  return (
    <section className={styles.zone} aria-label={t("label")}>
      <p role="status">
        {counted && zone
          ? zone.label
            ? t.rich("countIn", { count: counted.count, place: zone.label, strong })
            : t.rich("count", { count: counted.count, strong })
          : t("counting")}
      </p>
      <form className={styles.zoneForm} onSubmit={(event) => void onSubmit(event)}>
        <label htmlFor={inputId}>{t("change")}</label>
        <input
          id={inputId}
          value={query}
          maxLength={80}
          autoComplete="address-level2"
          placeholder={tPicker("placeLabel")}
          onChange={(event) => setQuery(event.target.value)}
        />
        <button type="submit" disabled={search === "searching"}>
          {t("apply")}
        </button>
      </form>
      {search !== "idle" && (
        <p className={styles.zoneHint} role="status">
          {tPicker(search)}
        </p>
      )}
    </section>
  );
}
