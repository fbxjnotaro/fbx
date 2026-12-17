"use client";

import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { AnimatedBackground } from "@/components/AnimatedBackground";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { appUrl } from "@/lib/firebase";

export default function HomePage() {
  const t = useTranslations();

  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 mx-auto flex max-w-3xl flex-1 flex-col justify-center px-6 py-16 md:px-12">
        <h1 className="text-4xl font-bold leading-tight text-white md:text-5xl">
          {t("home.title")}
        </h1>
        <p className="mt-4 text-lg text-white/85 md:text-xl">
          {t("home.subtitle")}
        </p>
        <div className="mt-10 flex flex-wrap gap-4">
          <Link
            href="/signup"
            className="rounded-full bg-fbx-primary px-6 py-3 font-semibold text-white shadow-lg hover:bg-fbx-primary/90"
          >
            {t("home.getStarted")}
          </Link>
          <Link
            href="/about"
            className="rounded-full border border-white/40 px-6 py-3 font-semibold text-white hover:bg-white/10"
          >
            {t("home.learnMore")}
          </Link>
          <Link
            href="/login"
            className="rounded-full px-6 py-3 text-sm font-medium text-white/80 underline-offset-4 hover:text-white hover:underline"
          >
            {t("common.logIn")}
          </Link>
          <a
            href={appUrl}
            className="rounded-full px-6 py-3 text-sm font-medium text-white/80 underline-offset-4 hover:text-white hover:underline"
          >
            {t("home.openApp")}
          </a>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
