"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";

export function CookieCategoryControls({
  preferences,
  onPreferencesChange,
  tone,
}: {
  preferences: boolean;
  onPreferencesChange: (next: boolean) => void;
  tone: "dark" | "light";
}) {
  const t = useTranslations("cookies");
  const necessaryId = useId();
  const preferencesId = useId();
  const dark = tone === "dark";
  const row = dark
    ? "flex items-center justify-between gap-3 rounded-lg border border-white/15 px-3 py-2"
    : "flex items-center justify-between gap-3 rounded-lg border border-fbx-line bg-white px-3 py-2";
  const title = dark ? "text-sm font-semibold text-white" : "text-sm font-semibold text-fbx-ink";
  const hint = dark ? "text-xs text-white/75" : "text-xs text-fbx-muted";
  const switchBase =
    "relative inline-flex h-11 w-14 shrink-0 items-center rounded-full border-2 px-1 focus-visible:outline-none focus-visible:ring-2";
  const switchOn = dark
    ? "border-white bg-white/20 focus-visible:ring-white"
    : "border-fbx-ink bg-fbx-ink/10 focus-visible:ring-fbx-ink";
  const switchOff = dark
    ? "border-white/50 bg-transparent focus-visible:ring-white"
    : "border-fbx-ink/40 bg-transparent focus-visible:ring-fbx-ink";
  const knobOn = dark ? "translate-x-5 bg-white" : "translate-x-5 bg-fbx-ink";
  const knobOff = dark ? "translate-x-0 bg-white/70" : "translate-x-0 bg-fbx-ink/50";

  return (
    <div className="flex flex-col gap-2">
      <div className={row}>
        <div>
          <p className={title} id={necessaryId}>
            {t("necessary")}
          </p>
          <p className={hint}>{t("necessaryHint")}</p>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked="true"
          aria-disabled="true"
          aria-labelledby={necessaryId}
          onClick={(event) => event.preventDefault()}
          className={`${switchBase} ${switchOn} cursor-not-allowed opacity-80`}
        >
          <span className="sr-only">{t("necessaryLocked")}</span>
          <span
            aria-hidden="true"
            className={`h-6 w-6 rounded-full transition-transform motion-reduce:transition-none ${knobOn}`}
          />
        </button>
      </div>
      <div className={row}>
        <div>
          <p className={title} id={preferencesId}>
            {t("preferences")}
          </p>
          <p className={hint}>{t("preferencesHint")}</p>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={preferences}
          aria-labelledby={preferencesId}
          onClick={() => onPreferencesChange(!preferences)}
          className={`${switchBase} ${preferences ? switchOn : switchOff}`}
        >
          <span className="sr-only">
            {preferences ? t("on") : t("off")}
          </span>
          <span
            aria-hidden="true"
            className={`h-6 w-6 rounded-full transition-transform motion-reduce:transition-none ${
              preferences ? knobOn : knobOff
            }`}
          />
        </button>
      </div>
    </div>
  );
}
