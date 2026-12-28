"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type FormEvent } from "react";
import plusStyles from "@/components/plus/plus.module.css";
import { CoreApiError } from "@/lib/core-api";
import { isSecondFactorRequired } from "@/lib/sell/second-factor-api";
import { ENTITY_TYPES, startSelling, type EntityType, type MySeller } from "@/lib/sell/seller-api";
import styles from "./sell.module.css";

export function SellerStart({
  business,
  onStarted,
  onLocked,
}: {
  business: MySeller["business"];
  onStarted: (mine: MySeller) => void;
  /** The second factor has run out while the form was open. */
  onLocked: () => void;
}) {
  const t = useTranslations("sell.start");
  const titleId = useId();
  const [title, setTitle] = useState(business?.title ?? "");
  const [entityType, setEntityType] = useState<EntityType | null>(business?.entity_type ?? null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<"failed" | "emailNotVerified" | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!entityType || sending) {
      return;
    }
    setSending(true);
    setError(null);
    try {
      onStarted(await startSelling(title.trim(), entityType));
    } catch (problem) {
      if (isSecondFactorRequired(problem)) {
        onLocked();
        return;
      }
      setError(
        problem instanceof CoreApiError && problem.message === "email_not_verified"
          ? "emailNotVerified"
          : "failed",
      );
      setSending(false);
    }
  }

  return (
    <form className={plusStyles.panel} onSubmit={(event) => void onSubmit(event)}>
      <p>{t("intro")}</p>
      <label htmlFor={titleId} className={styles.label}>
        {t("name")}
      </label>
      <input
        id={titleId}
        className={styles.textInput}
        value={title}
        maxLength={255}
        required
        readOnly={business !== null}
        autoComplete="organization"
        onChange={(event) => setTitle(event.target.value)}
      />
      <fieldset className={styles.choices} disabled={business?.entity_type != null}>
        <legend className={styles.label}>{t("entity.label")}</legend>
        {ENTITY_TYPES.map((value) => (
          <label key={value} className={styles.choice}>
            <input
              type="radio"
              name="entity"
              value={value}
              required
              checked={entityType === value}
              onChange={() => setEntityType(value)}
            />
            {t(`entity.${value}`)}
          </label>
        ))}
      </fieldset>
      <p className={styles.notice}>{t("taxNotice")}</p>
      {error && (
        <p className={plusStyles.problem} role="alert">
          {t(error)}
        </p>
      )}
      <div className={plusStyles.actions}>
        <button
          type="submit"
          className={`${plusStyles.button} ${plusStyles.primary}`}
          disabled={sending || !entityType || title.trim() === ""}
        >
          {sending ? t("sending") : t("submit")}
        </button>
      </div>
    </form>
  );
}
