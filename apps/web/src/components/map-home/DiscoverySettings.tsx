"use client";

import { useTranslations } from "next-intl";
import { useId } from "react";
import { INTEREST_TAGS, INTERESTS, type Interest } from "@/lib/map-home/types";
import { MapHomeDialog } from "./MapHomeDialog";
import styles from "./map-home.module.css";

export function DiscoverySettings({
  open,
  onClose,
  interestTags,
  seesOffers,
  saveFailed,
  onChange,
}: {
  open: boolean;
  onClose: () => void;
  /** Null when the profile could not be loaded, so nothing can be saved. */
  interestTags: readonly string[] | null;
  seesOffers: boolean;
  saveFailed: boolean;
  onChange: (interestTags: string[]) => void;
}) {
  const t = useTranslations("mapHome");
  const titleId = useId();
  const shown = INTERESTS.filter((interest) => seesOffers || interest !== "freeFoodDrinks");
  const isOn = (interest: Interest) =>
    INTEREST_TAGS[interest].some((tag) => interestTags?.includes(tag));

  function toggle(interest: Interest, on: boolean) {
    const next = shown.filter((other) => (other === interest ? on : isOn(other)));
    onChange(next.flatMap((other) => INTEREST_TAGS[other]));
  }

  return (
    <MapHomeDialog open={open} onClose={onClose} labelledBy={titleId}>
      <h2 id={titleId} className={styles.dialogTitle}>
        {t("settings.title")}
      </h2>
      <fieldset className={styles.fieldset} disabled={interestTags === null}>
        <legend>{t("settings.interests")}</legend>
        {shown.map((interest) => (
          <label key={interest} className={styles.checkRow}>
            <input
              type="checkbox"
              checked={isOn(interest)}
              onChange={(event) => toggle(interest, event.target.checked)}
            />
            {t(`settings.interest.${interest}`)}
          </label>
        ))}
      </fieldset>
      <p
        className={`${styles.hint} ${interestTags === null || saveFailed ? styles.hintError : ""}`}
        aria-live="polite"
      >
        {interestTags === null
          ? t("settings.unavailable")
          : saveFailed
            ? t("settings.saveFailed")
            : t("settings.hint")}
      </p>
      <div className={styles.dialogFooter}>
        <button type="button" className={styles.chip} onClick={onClose}>
          {t("settings.close")}
        </button>
      </div>
    </MapHomeDialog>
  );
}
