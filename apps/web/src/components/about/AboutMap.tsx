"use client";

import { useTranslations } from "next-intl";
import { AboutIllustrationMap } from "@/components/about/illustrations/AboutIllustrationMap";

export function AboutMap() {
  const t = useTranslations("about.map");

  return (
    <section className="mt-20">
      <div className="flex flex-col items-center gap-8 md:flex-row md:gap-12">
        <div className="w-full max-w-xs shrink-0 md:max-w-sm">
          <AboutIllustrationMap className="h-auto w-full" />
        </div>
        <div className="flex-1 text-center md:text-left">
          <h2 className="text-2xl font-bold text-white md:text-3xl">
            {t("title")}
          </h2>
          <p className="mt-3 text-base leading-relaxed text-white/80">
            {t("body")}
          </p>
        </div>
      </div>
    </section>
  );
}
