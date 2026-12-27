import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AboutPageShell } from "@/components/about/AboutPageShell";
import { PricingHeader } from "@/components/plus/PricingHeader";
import { PricingLoading, PricingPlans } from "@/components/plus/PricingPlans";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "plus.pricing" });
  return { title: t("metadataTitle"), description: t("subtitle") };
}

export default async function PricingRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("plus.pricing");
  return (
    <AboutPageShell header={<PricingHeader />}>
      <h1 className="text-center text-4xl font-bold leading-tight text-white md:text-5xl">
        {t("title")}
      </h1>
      <p className="mx-auto mt-4 max-w-2xl text-center text-lg text-white/85">{t("subtitle")}</p>
      <Suspense fallback={<PricingLoading />}>
        <PricingPlans />
      </Suspense>
    </AboutPageShell>
  );
}
