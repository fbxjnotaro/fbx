import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { AppNavigation } from "@/components/map-home/AppNavigation";
import { EventSales } from "@/components/tickets/EventSales";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string; id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "tickets.sales" });
  return { title: t("metadataTitle") };
}

export default async function EventSalesPage({ params }: Props) {
  const { id } = await params;
  return (
    <>
      <AppNavigation />
      <EventSales eventId={id} />
    </>
  );
}
