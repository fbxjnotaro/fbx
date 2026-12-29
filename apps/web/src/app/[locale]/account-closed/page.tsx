import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AnimatedBackground } from "@/components/AnimatedBackground";
import { SiteHeader } from "@/components/SiteHeader";
import { Link } from "@/i18n/navigation";
import type { AppLocale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale: locale as AppLocale, namespace: "account.closed" });
  return { title: t("metadataTitle"), robots: { index: false } };
}

export default async function AccountClosedRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("account.closed");
  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 flex flex-1 items-center justify-center px-6 py-12">
        <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
          <h1 className="mb-4 text-2xl font-bold text-white">{t("title")}</h1>
          <p className="mb-6 text-sm text-white/80">{t("body")}</p>
          <Link href="/" className="text-fbx-primary hover:underline">
            {t("home")}
          </Link>
        </div>
      </main>
    </div>
  );
}
