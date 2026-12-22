"use client";

import { useTranslations } from "next-intl";
import { useState, useSyncExternalStore } from "react";
import { CookieCategoryControls } from "@/components/CookieCategoryControls";
import {
  readConsent,
  subscribeConsent,
  writeConsent,
  type CookieConsent,
} from "@/lib/cookie-consent";

function consentSnapshot(): CookieConsent | null {
  return readConsent();
}

function serverConsent(): null {
  return null;
}

export function CookieConsentControls() {
  const t = useTranslations("cookies");
  const consent = useSyncExternalStore(subscribeConsent, consentSnapshot, serverConsent);
  const [draft, setDraft] = useState<{ at: string | null; value: boolean } | null>(null);
  const stamp = consent?.decidedAt ?? null;
  const preferences =
    draft && draft.at === stamp ? draft.value : consent?.preferences === true;
  const status =
    consent === null
      ? t("statusUndecided")
      : consent.preferences
        ? t("statusPreferencesOn")
        : t("statusPreferencesOff");

  return (
    <section className="mt-10 rounded-xl border border-white/15 bg-zinc-950/95 p-4">
      <h2 className="text-xl font-semibold text-white">{t("pageControlsTitle")}</h2>
      <p className="mt-2 text-sm text-white/85">{status}</p>
      <div className="mt-4">
        <CookieCategoryControls
          preferences={preferences}
          onPreferencesChange={(value) => setDraft({ at: stamp, value })}
          tone="dark"
        />
      </div>
      <button
        type="button"
        className="mt-4 min-h-11 min-w-11 rounded-lg border border-white/40 px-4 py-2 text-sm font-semibold text-white hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
        onClick={() => {
          writeConsent(preferences);
          setDraft(null);
        }}
      >
        {t("save")}
      </button>
    </section>
  );
}
