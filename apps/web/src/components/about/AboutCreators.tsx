"use client";

import { useTranslations } from "next-intl";

const CREATOR_KEYS = ["common", "partner", "business"] as const;

export function AboutCreators() {
  const t = useTranslations("about.creators");

  return (
    <section className="mt-20">
      <h2 className="text-center text-2xl font-bold text-white md:text-3xl">
        {t("heading")}
      </h2>
      <p className="mx-auto mt-4 max-w-2xl text-center text-white/80">
        {t("intro")}
      </p>
      <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
        {CREATOR_KEYS.map((key) => (
          <div
            key={key}
            className="rounded-2xl border border-white/10 bg-white/5 p-6"
          >
            <h3 className="font-semibold text-white">{t(`${key}.title`)}</h3>
            <p className="mt-2 text-sm leading-relaxed text-white/75">
              {t(`${key}.body`)}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
