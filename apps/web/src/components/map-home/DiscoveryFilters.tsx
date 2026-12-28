"use client";

import { useTranslations } from "next-intl";
import type { Benefit, EventKind, Filters } from "@/lib/map-home/types";
import styles from "./map-home.module.css";

export function DiscoveryFilters({
  filters,
  kinds,
  benefits: shown,
  onChange,
}: {
  filters: Filters;
  kinds: readonly EventKind[];
  benefits: readonly Benefit[];
  onChange: (filters: Filters) => void;
}) {
  const t = useTranslations("mapHome");
  const showingAll = filters.kind === null && filters.benefits.size === 0;

  function toggleBenefit(benefit: Benefit) {
    const benefits = new Set(filters.benefits);
    if (benefits.has(benefit)) {
      benefits.delete(benefit);
    } else {
      benefits.add(benefit);
    }
    onChange({ ...filters, benefits });
  }

  return (
    <div role="group" aria-label={t("filters.label")} className={styles.filters}>
      <button
        type="button"
        className={styles.chip}
        aria-pressed={showingAll}
        onClick={() => onChange({ ...filters, kind: null, benefits: new Set() })}
      >
        {t("filters.all")}
      </button>
      {kinds.map((kind) => (
        <button
          key={kind}
          type="button"
          className={styles.chip}
          aria-pressed={filters.kind === kind}
          onClick={() => onChange({ ...filters, kind: filters.kind === kind ? null : kind })}
        >
          {t(`kinds.${kind}`)}
        </button>
      ))}
      {shown.map((benefit) => (
        <button
          key={benefit}
          type="button"
          className={styles.chip}
          aria-pressed={filters.benefits.has(benefit)}
          onClick={() => toggleBenefit(benefit)}
        >
          {t(`benefits.${benefit}`)}
        </button>
      ))}
    </div>
  );
}
