"use client";

import { useTranslations } from "next-intl";
import { useEffect, useId, useState, type FormEvent } from "react";
import plusStyles from "@/components/plus/plus.module.css";
import { CoreApiError } from "@/lib/core-api";
import { isSecondFactorRequired } from "@/lib/sell/second-factor-api";
import { fetchMySeller, saveTaxDetails, type SellerTax as Tax } from "@/lib/sell/seller-api";
import { SecondFactorPrompt } from "./SecondFactor";
import { useSeller } from "./SellerArea";
import styles from "./sell.module.css";

const RATES = [810, 260, 380, 0] as const;

const EMPTY: Tax = {
  legal_name: null,
  street: null,
  postal_code: null,
  city: null,
  uid: null,
  vat_rate_bps: null,
};

export function SellerTax() {
  const { secondFactor, reloadSecondFactor } = useSeller();
  return secondFactor.verified ? (
    <TaxForm onLocked={reloadSecondFactor} />
  ) : (
    <section className={plusStyles.panel}>
      <SecondFactorPrompt enabled={secondFactor.enabled} onChange={reloadSecondFactor} />
    </section>
  );
}

function TaxForm({ onLocked }: { onLocked: () => void }) {
  const t = useTranslations("sell.tax");
  const ids = {
    legalName: useId(),
    street: useId(),
    postalCode: useId(),
    city: useId(),
    uid: useId(),
    rate: useId(),
  };
  const [businessId, setBusinessId] = useState<string | null>(null);
  const [tax, setTax] = useState<Tax>(EMPTY);
  const [registered, setRegistered] = useState(false);
  const [sending, setSending] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<"failed" | "invalidUid" | "addressIncomplete" | "taxDetailsIncomplete" | null>(
    null,
  );

  useEffect(() => {
    fetchMySeller().then((mine) => {
      if (!mine.business) {
        return;
      }
      setBusinessId(mine.business.id);
      setTax(mine.business.tax);
      setRegistered(mine.business.tax.vat_rate_bps !== null);
    }).catch(() => setError("failed"));
  }, []);

  function field(name: keyof Tax, value: string) {
    setTax((current) => ({ ...current, [name]: value }));
    setSaved(false);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!businessId || sending) {
      return;
    }
    setSending(true);
    setError(null);
    setSaved(false);
    try {
      const mine = await saveTaxDetails(businessId, {
        ...tax,
        vat_rate_bps: registered ? (tax.vat_rate_bps ?? 810) : null,
      });
      if (mine.business) {
        setTax(mine.business.tax);
        setRegistered(mine.business.tax.vat_rate_bps !== null);
      }
      setSaved(true);
    } catch (problem) {
      if (isSecondFactorRequired(problem)) {
        onLocked();
        return;
      }
      const detail = problem instanceof CoreApiError ? problem.message : "";
      setError(
        detail === "invalid_uid"
          ? "invalidUid"
          : detail === "address_incomplete"
            ? "addressIncomplete"
            : detail === "tax_details_incomplete"
              ? "taxDetailsIncomplete"
              : "failed",
      );
    }
    setSending(false);
  }

  return (
    <form className={plusStyles.panel} onSubmit={(event) => void onSubmit(event)}>
      <h2>{t("title")}</h2>
      <p>{t("intro")}</p>
      {(
        [
          ["legal_name", "legalName", ids.legalName],
          ["street", "street", ids.street],
          ["postal_code", "postalCode", ids.postalCode],
          ["city", "city", ids.city],
          ["uid", "uid", ids.uid],
        ] as const
      ).map(([name, label, id]) => (
        <div key={name}>
          <label htmlFor={id} className={styles.label}>
            {t(label)}
          </label>
          <input
            id={id}
            className={styles.textInput}
            value={tax[name] ?? ""}
            onChange={(event) => field(name, event.target.value)}
          />
          {name === "uid" && <p className={styles.notice}>{t("uidHint")}</p>}
        </div>
      ))}
      <fieldset className={styles.choices}>
        <legend className={styles.label}>{t("registered")}</legend>
        <label className={styles.choice}>
          <input
            type="radio"
            name="registered"
            checked={!registered}
            onChange={() => {
              setRegistered(false);
              setSaved(false);
            }}
          />
          {t("no")}
        </label>
        <label className={styles.choice}>
          <input
            type="radio"
            name="registered"
            checked={registered}
            onChange={() => {
              setRegistered(true);
              setTax((current) => ({ ...current, vat_rate_bps: current.vat_rate_bps ?? 810 }));
              setSaved(false);
            }}
          />
          {t("yes")}
        </label>
      </fieldset>
      {registered && (
        <>
          <label htmlFor={ids.rate} className={styles.label}>
            {t("rate")}
          </label>
          <select
            id={ids.rate}
            className={styles.textInput}
            value={tax.vat_rate_bps ?? 810}
            onChange={(event) => {
              setTax((current) => ({ ...current, vat_rate_bps: Number(event.target.value) }));
              setSaved(false);
            }}
          >
            {RATES.map((rate) => (
              <option key={rate} value={rate}>
                {t(`rates.${rate}`)}
              </option>
            ))}
          </select>
          <p className={styles.notice}>{t("responsibility")}</p>
        </>
      )}
      {error && (
        <p className={plusStyles.problem} role="alert">
          {t(error)}
        </p>
      )}
      {saved && (
        <p className={styles.notice} role="status">
          {t("saved")}
        </p>
      )}
      <div className={plusStyles.actions}>
        <button type="submit" className={`${plusStyles.button} ${plusStyles.primary}`} disabled={sending || !businessId}>
          {sending ? t("saving") : t("save")}
        </button>
      </div>
    </form>
  );
}
