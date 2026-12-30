import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { PlusPageShell } from "@/components/plus/PlusPageShell";
import { OrderView } from "@/components/tickets/OrderView";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string; id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "tickets.order" });
  return { title: t("metadataTitle") };
}

export default async function OrderRoute({ params }: Props) {
  const { locale, id } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("tickets.order");
  return (
    <PlusPageShell title={t("title")}>
      <OrderView orderId={id} />
    </PlusPageShell>
  );
}
