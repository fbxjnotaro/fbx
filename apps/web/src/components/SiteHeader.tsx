"use client";

import Image from "next/image";
import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { usePlusEnabled } from "@/lib/plus/use-plus-enabled";

export function SiteHeader({ signedIn = false }: { signedIn?: boolean }) {
  const t = useTranslations();
  const plusEnabled = usePlusEnabled();

  return (
    <header className="relative z-30 flex flex-wrap items-center justify-between gap-y-3 overflow-visible px-6 py-5 md:px-12">
      <Link href="/" className="block shrink-0 hover:opacity-90">
        <Image
          src="/logo-lockup-on-dark.svg"
          alt={t("header.logoAlt")}
          width={218}
          height={56}
          className="h-11 w-auto max-w-none md:h-14"
          unoptimized
          priority
        />
      </Link>
      <nav className="flex items-center gap-3 text-sm font-medium text-white/90 md:gap-4">
        <LanguageSwitcher />
        <Link href="/about" className="hidden hover:text-white sm:inline">
          {t("header.about")}
        </Link>
        {plusEnabled && (
          <Link href="/pricing" className="hidden hover:text-white sm:inline">
            {t("header.pricing")}
          </Link>
        )}
        {signedIn ? (
          <Link href="/explore" className="text-white underline-offset-4 hover:underline">
            {t("appShell.nav.explore")}
          </Link>
        ) : (
          <>
            <Link href="/login" className="hover:text-white">
              {t("common.logIn")}
            </Link>
            <Link
              href="/signup"
              className="text-white underline-offset-4 hover:underline"
            >
              {t("common.signUp")}
            </Link>
          </>
        )}
      </nav>
    </header>
  );
}
