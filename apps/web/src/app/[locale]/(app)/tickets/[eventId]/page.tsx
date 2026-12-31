import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { PlusPageShell } from "@/components/plus/PlusPageShell";
import { TicketCheckout } from "@/components/tickets/TicketCheckout";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string; eventId: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "tickets.checkout" });
  return { title: t("metadataTitle") };
}

export default async function TicketCheckoutRoute({ params }: Props) {
  const { locale, eventId } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("tickets.checkout");
  return (
    <PlusPageShell title={t("title")}>
      <TicketCheckout eventId={eventId} />
    </PlusPageShell>
  );
}
