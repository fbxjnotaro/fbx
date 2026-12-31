import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { EventsList } from "@/components/events/EventsList";
import { AppNavigation } from "@/components/map-home/AppNavigation";
import type { AppLocale } from "@/i18n/routing";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "events" });
  return { title: t("metadata.list") };
}

export default async function EventsPage({
  searchParams,
}: {
  searchParams: Promise<{ photos?: string; share?: string }>;
}) {
  const { photos, share } = await searchParams;
  return (
    <>
      <AppNavigation />
      <EventsList photosWait={photos === "waiting"} share={share} />
    </>
  );
}
