import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { EventImport } from "@/components/events/EventImport";
import { AppNavigation } from "@/components/map-home/AppNavigation";
import type { AppLocale } from "@/i18n/routing";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "events" });
  return { title: t("metadata.import") };
}

export default function ImportEventsPage() {
  return (
    <>
      <AppNavigation />
      <EventImport />
    </>
  );
}
