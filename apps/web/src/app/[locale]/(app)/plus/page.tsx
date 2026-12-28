import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { PlusManager } from "@/components/plus/PlusManager";
import { PlusPageShell } from "@/components/plus/PlusPageShell";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "plus.manage" });
  return { title: t("metadataTitle") };
}

export default async function PlusManagerRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("plus.manage");
  return (
    <PlusPageShell title={t("title")}>
      <PlusManager />
    </PlusPageShell>
  );
}
