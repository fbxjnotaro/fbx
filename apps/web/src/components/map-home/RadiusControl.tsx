"use client";

import { useTranslations } from "next-intl";
import { useId } from "react";
import { MAX_RADIUS_KM, MIN_RADIUS_KM } from "@/lib/map-home/types";
import styles from "./map-home.module.css";

export function RadiusControl({
  value,
  onChange,
}: {
  value: number;
  onChange: (km: number) => void;
}) {
  const t = useTranslations("mapHome");
  const id = useId();
  return (
    <div className={styles.dialogSection}>
      <label htmlFor={id} className={styles.dialogLabel}>
        {t("picker.radiusLabel")} · <output htmlFor={id}>{t("location.km", { km: value })}</output>
      </label>
      <input
        id={id}
        type="range"
        min={MIN_RADIUS_KM}
        max={MAX_RADIUS_KM}
        step={1}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className={styles.range}
      />
    </div>
  );
}
