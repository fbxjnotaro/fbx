"use client";

import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { CookieSettingsControl } from "@/components/CookieSettingsControl";
import { usePlusEnabled } from "@/lib/plus/use-plus-enabled";

export function SiteFooter() {
  const t = useTranslations();
  const plusEnabled = usePlusEnabled();
  const year = new Date().getFullYear();

  return (
    <footer className="relative z-10 border-t border-white/10 px-6 py-6 text-center text-sm text-white/60 md:px-12">
      <Link href="/about" className="hover:text-white">
        {t("footer.about")}
      </Link>
      {" · "}
      {plusEnabled && (
        <>
          <Link href="/pricing" className="hover:text-white">
            {t("header.pricing")}
          </Link>
          {" · "}
        </>
      )}
      <Link href="/privacy" className="hover:text-white">
        {t("footer.privacy")}
      </Link>
      {" · "}
      <Link href="/cookies" className="hover:text-white">
        {t("footer.cookies")}
      </Link>
      {" · "}
      <CookieSettingsControl />
      {" · "}
      <Link href="/terms" className="hover:text-white">
        {t("footer.terms")}
      </Link>
      <p className="mt-2">{t("footer.copyright", { year })}</p>
    </footer>
  );
}
