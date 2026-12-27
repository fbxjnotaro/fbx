import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { PlusCheckout } from "@/components/plus/PlusCheckout";
import { PlusPageShell } from "@/components/plus/PlusPageShell";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "plus.checkout" });
  return { title: t("metadataTitle") };
}

export default async function PlusCheckoutRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("plus.checkout");
  return (
    <PlusPageShell title={t("title")}>
      <PlusCheckout />
    </PlusPageShell>
  );
}
