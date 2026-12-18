import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { AppNavigation } from "@/components/map-home/AppNavigation";
import styles from "@/components/map-home/map-home.module.css";
import { Link } from "@/i18n/navigation";
import type { AppLocale } from "@/i18n/routing";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "dashboard" });
  return { title: t("metadataTitle") };
}

export default function DashboardPage() {
  const t = useTranslations("dashboard");
  return (
    <>
      <AppNavigation />
      <main className={styles.stub}>
        <h1>{t("title")}</h1>
        <p>{t("body")}</p>
        <Link href="/events" className={styles.stubLink}>
          {t("manageEvents")}
        </Link>{" "}
        <Link href="/explore" className={styles.stubLink}>
          {t("backToExplore")}
        </Link>
      </main>
    </>
  );
}
