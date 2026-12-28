import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { ReactNode } from "react";
import { PlusPageShell } from "@/components/plus/PlusPageShell";
import { SellerArea } from "@/components/sell/SellerArea";
import type { AppLocale } from "@/i18n/routing";

type Props = { children: ReactNode; params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "sell" });
  return { title: t("metadataTitle") };
}

export default async function SellLayout({ children, params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("sell");
  return (
    <PlusPageShell title={t("title")}>
      <SellerArea>{children}</SellerArea>
    </PlusPageShell>
  );
}
