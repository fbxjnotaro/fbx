"use client";

import { useTranslations } from "next-intl";

const PILLAR_KEYS = ["matched", "local", "fair"] as const;

export function AboutPillars() {
  const t = useTranslations("about.pillars");

  return (
    <section className="mt-20">
      <h2 className="text-center text-2xl font-bold text-white md:text-3xl">
        {t("heading")}
      </h2>
      <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
        {PILLAR_KEYS.map((key) => (
          <div
            key={key}
            className="rounded-2xl border border-white/15 bg-white/5 p-6 backdrop-blur-sm"
          >
            <h3 className="text-lg font-semibold text-fbx-primary">
              {t(`${key}.title`)}
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-white/80">
              {t(`${key}.body`)}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
