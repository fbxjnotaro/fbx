import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { MapHomeShell } from "@/components/map-home/MapHomeShell";
import type { AppLocale } from "@/i18n/routing";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "mapHome" });
  return { title: t("metadataTitle") };
}

export default function ExplorePage() {
  return <MapHomeShell />;
}
