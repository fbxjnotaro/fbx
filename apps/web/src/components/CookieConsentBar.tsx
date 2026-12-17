"use client";

import { Link, usePathname } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { hasAcceptedCookies, setCookiesAccepted } from "@/lib/cookie-consent";

/** Authenticated Map Home / Dashboard own the bottom edge (controls + mobile nav). */
const HIDE_ON = new Set(["/explore", "/dashboard"]);

export function CookieConsentBar() {
  const t = useTranslations("cookies");
  const tCommon = useTranslations("common");
  const pathname = usePathname();
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!hasAcceptedCookies()) {
      setVisible(true);
    }
  }, []);

  function onAccept() {
    setCookiesAccepted();
    setVisible(false);
  }

  if (!visible || HIDE_ON.has(pathname)) {
    return null;
  }

  return (
    <div
      role="dialog"
      aria-labelledby="cookie-consent-title"
      aria-describedby="cookie-consent-desc"
      className="fixed inset-x-0 bottom-0 z-50 border-t border-white/15 bg-zinc-950/95 px-4 py-4 shadow-2xl backdrop-blur-md md:px-8"
    >
      <div className="mx-auto flex max-w-5xl flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <p
          id="cookie-consent-desc"
          className="text-sm leading-relaxed text-white/90 md:text-base"
        >
          <span id="cookie-consent-title" className="sr-only">
            {t("title")}
          </span>
          {t("intro")}{" "}
          <Link
            href="/privacy"
            className="font-medium text-fbx-primary hover:underline"
          >
            {t("privacyLink")}
          </Link>
          .
        </p>
        <button
          type="button"
          onClick={onAccept}
          className="shrink-0 rounded-lg bg-fbx-primary px-8 py-2.5 text-sm font-semibold text-white hover:bg-fbx-primary/90 sm:min-w-[8rem]"
        >
          {tCommon("accept")}
        </button>
      </div>
    </div>
  );
}
