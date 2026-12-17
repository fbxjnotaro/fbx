import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AboutCreators } from "@/components/about/AboutCreators";
import { AboutCtaBand } from "@/components/about/AboutCtaBand";
import { AboutHero } from "@/components/about/AboutHero";
import { AboutMap } from "@/components/about/AboutMap";
import { AboutPageShell } from "@/components/about/AboutPageShell";
import { AboutPillars } from "@/components/about/AboutPillars";
import { AboutStats } from "@/components/about/AboutStats";
import { AboutSteps } from "@/components/about/AboutSteps";
import type { AppLocale } from "@/i18n/routing";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({
    locale: locale as AppLocale,
    namespace: "about.metadata",
  });
  return {
    title: t("title"),
    description: t("description"),
  };
}

export default async function AboutPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);

  return (
    <AboutPageShell>
      <AboutHero />
      <AboutSteps />
      <AboutMap />
      <AboutPillars />
      <AboutCreators />
      <AboutStats />
      <AboutCtaBand />
    </AboutPageShell>
  );
}
