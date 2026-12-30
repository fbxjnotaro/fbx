"use client";

import { useTranslations } from "next-intl";
import { Icon } from "@/components/Icon";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import type { Benefit, EventKind, Filters } from "@/lib/map-home/types";
import styles from "./map-home.module.css";

export function DiscoveryFilters({
  filters,
  kinds,
  benefits: shown,
  locked,
  onChange,
  onLocked,
}: {
  filters: Filters;
  kinds: readonly EventKind[];
  benefits: readonly Benefit[];
  /** Shown with a lock: the account needs fbx Plus to use them. */
  locked: readonly Benefit[];
  onChange: (filters: Filters) => void;
  onLocked: () => void;
}) {
  const t = useTranslations("mapHome");
  const touch = useTouchLayout();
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
          {touch && <Icon name={kind} size={18} />}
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
      {locked.map((benefit) => (
        <button
          key={benefit}
          type="button"
          className={`${styles.chip} ${styles.chipLocked}`}
          aria-haspopup="dialog"
          onClick={onLocked}
        >
          <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
            <path d="M5 7V5a3 3 0 0 1 6 0v2" fill="none" stroke="currentColor" strokeWidth="1.8" />
            <rect x="3" y="7" width="10" height="7" rx="1.5" fill="currentColor" />
          </svg>
          {t(`benefits.${benefit}`)}
          <span className={styles.plusTag}>Plus</span>
        </button>
      ))}
    </div>
  );
}
