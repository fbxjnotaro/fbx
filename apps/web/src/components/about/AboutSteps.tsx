"use client";

import type { ComponentType } from "react";
import { useTranslations } from "next-intl";
import { AboutIllustrationDiscovery } from "@/components/about/illustrations/AboutIllustrationDiscovery";
import { AboutIllustrationJoin } from "@/components/about/illustrations/AboutIllustrationJoin";
import { AboutIllustrationProfile } from "@/components/about/illustrations/AboutIllustrationProfile";
import { AboutIllustrationCreate } from "@/components/about/illustrations/AboutIllustrationCreate";

const STEP_ILLUSTRATIONS: ComponentType<{ className?: string }>[] = [
  AboutIllustrationJoin,
  AboutIllustrationProfile,
  AboutIllustrationDiscovery,
  AboutIllustrationCreate,
];

const STEP_KEYS = ["step1", "step2", "step3", "step4"] as const;

export function AboutSteps() {
  const t = useTranslations("about.steps");

  return (
    <section className="mt-20">
      <h2 className="text-center text-2xl font-bold text-white md:text-3xl">
        {t("heading")}
      </h2>
      <div className="mt-12 flex flex-col gap-16">
        {STEP_KEYS.map((key, index) => {
          const Illustration = STEP_ILLUSTRATIONS[index];
          const reverse = index % 2 === 1;

          return (
            <div
              key={key}
              className={`flex flex-col items-center gap-8 md:flex-row md:gap-12 ${
                reverse ? "md:flex-row-reverse" : ""
              }`}
            >
              <div className="w-full max-w-xs shrink-0 md:max-w-sm">
                <Illustration className="h-auto w-full" />
              </div>
              <div className="flex-1 text-center md:text-left">
                <h3 className="text-xl font-semibold text-white md:text-2xl">
                  {t(`${key}.title`)}
                </h3>
                <p className="mt-3 text-base leading-relaxed text-white/80">
                  {t(`${key}.body`)}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
