"use client";

import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { appUrl } from "@/lib/firebase";

export function AboutCtaBand() {
  const tAbout = useTranslations("about.cta");
  const t = useTranslations();

  return (
    <section className="mt-20 rounded-2xl border border-white/15 bg-white/5 px-6 py-12 text-center backdrop-blur-sm md:px-12">
      <h2 className="text-2xl font-bold text-white md:text-3xl">
        {tAbout("title")}
      </h2>
      <p className="mx-auto mt-3 max-w-md text-white/80">{tAbout("subtitle")}</p>
      <div className="mt-8 flex flex-wrap justify-center gap-4">
        <Link
          href="/signup"
          className="rounded-full bg-fbx-primary px-6 py-3 font-semibold text-white shadow-lg hover:bg-fbx-primary/90"
        >
          {t("home.getStarted")}
        </Link>
        <Link
          href="/login"
          className="rounded-full border border-white/40 px-6 py-3 font-semibold text-white hover:bg-white/10"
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
    </section>
  );
}
