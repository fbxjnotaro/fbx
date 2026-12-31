import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountHub } from "@/components/account/AccountHub";
import { AppNavigation } from "@/components/map-home/AppNavigation";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "appShell.nav" });
  return { title: `${t("account")} · Functional Box` };
}

export default async function ProfileRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <>
      <AppNavigation />
      <AccountHub />
    </>
  );
}
