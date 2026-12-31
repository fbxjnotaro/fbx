"use client";

import { useTranslations } from "next-intl";
import {
  COOKIES_CONTROL_ID,
  openCookieConsent,
} from "@/lib/cookie-consent";

export function CookieSettingsControl({ className }: { className?: string }) {
  const t = useTranslations("cookies");
  return (
    <button
      type="button"
      id={COOKIES_CONTROL_ID}
      onClick={openCookieConsent}
      className={
        className ??
        "min-h-11 min-w-11 rounded-md px-2 py-2 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
      }
    >
      {t("settingsControl")}
    </button>
  );
}
