"use client";

import { useTranslations } from "next-intl";
import { useId } from "react";
import { EVENT_KINDS, type EventKind, type Preferences } from "@/lib/map-home/types";
import { MapHomeDialog } from "./MapHomeDialog";
import styles from "./map-home.module.css";

export function DiscoverySettings({
  open,
  onClose,
  preferences,
  onChange,
}: {
  open: boolean;
  onClose: () => void;
  preferences: Preferences;
  onChange: (preferences: Preferences) => void;
}) {
  const t = useTranslations("mapHome");
  const titleId = useId();

  function toggleInterest(kind: EventKind, checked: boolean) {
    const interests = checked
      ? [...preferences.interests, kind]
      : preferences.interests.filter((interest) => interest !== kind);
    onChange({ ...preferences, interests });
  }

  return (
    <MapHomeDialog open={open} onClose={onClose} labelledBy={titleId}>
      <h2 id={titleId} className={styles.dialogTitle}>
        {t("settings.title")}
      </h2>
      <label className={styles.checkRow}>
        <input
          type="checkbox"
          checked={preferences.prioritizePerks}
          onChange={(event) => onChange({ ...preferences, prioritizePerks: event.target.checked })}
        />
        {t("settings.perks")}
      </label>
      <fieldset className={styles.fieldset}>
        <legend>{t("settings.interests")}</legend>
        {EVENT_KINDS.map((kind) => (
          <label key={kind} className={styles.checkRow}>
            <input
              type="checkbox"
              checked={preferences.interests.includes(kind)}
              onChange={(event) => toggleInterest(kind, event.target.checked)}
            />
            {t(`kinds.${kind}`)}
          </label>
        ))}
      </fieldset>
      <p className={styles.hint}>{t("settings.hint")}</p>
      <div className={styles.dialogFooter}>
        <button type="button" className={styles.chip} onClick={onClose}>
          {t("settings.close")}
        </button>
      </div>
    </MapHomeDialog>
  );
}
