"use client";

import { useTranslations } from "next-intl";

export function AboutHero() {
  const t = useTranslations("about.hero");

  return (
    <section className="text-center">
      <h1 className="text-4xl font-bold leading-tight text-white md:text-5xl">
        {t("title")}
      </h1>
      <p className="mx-auto mt-4 max-w-2xl text-lg text-white/85 md:text-xl">
        {t("subtitle")}
      </p>
    </section>
  );
}
