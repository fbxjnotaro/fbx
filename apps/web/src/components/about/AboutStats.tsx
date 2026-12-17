"use client";

import { useTranslations } from "next-intl";

export function AboutStats() {
  const t = useTranslations("about.stats");

  return (
    <section className="mt-20 text-center">
      <p className="text-lg font-medium text-white">{t("line1")}</p>
      <p className="mt-2 text-white/70">{t("line2")}</p>
    </section>
  );
}
