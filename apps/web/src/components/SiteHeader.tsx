"use client";

import Image from "next/image";
import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";

export function SiteHeader() {
  const t = useTranslations();

  return (
    <header className="relative z-30 flex items-center justify-between overflow-visible px-6 py-5 md:px-12">
      <Link href="/" className="block hover:opacity-90">
        <Image
          src="/logo.svg"
          alt={t("header.logoAlt")}
          width={52}
          height={52}
          className="h-11 w-11 md:h-14 md:w-14"
          priority
        />
      </Link>
      <nav className="flex items-center gap-3 text-sm font-medium text-white/90 md:gap-4">
        <LanguageSwitcher />
        <Link href="/about" className="hidden hover:text-white sm:inline">
          {t("header.about")}
        </Link>
        <Link href="/login" className="hover:text-white">
          {t("common.logIn")}
        </Link>
        <Link
          href="/signup"
          className="rounded-full bg-fbx-primary px-4 py-2 text-white shadow-lg hover:bg-fbx-primary/90"
        >
          {t("common.signUp")}
        </Link>
      </nav>
    </header>
  );
}
