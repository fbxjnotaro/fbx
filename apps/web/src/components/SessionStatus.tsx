"use client";

import { useTranslations } from "next-intl";
import { requestSessionCheck } from "@/lib/core-api";

/** Shown while the session is unknown. When the check fails, it always offers a way out. */
export function SessionStatus({ failed }: { failed: boolean }) {
  const t = useTranslations("appShell");
  return (
    <div className="grid min-h-dvh place-items-center bg-[#f7f6f4] px-6 text-sm text-[#59665d]">
      {failed ? (
        <div className="max-w-sm text-center" role="alert">
          <p className="text-base">{t("sessionFailed")}</p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <button
              type="button"
              className="min-h-11 rounded-full bg-fbx-primary! px-5! font-semibold! text-fbx-ink!"
              onClick={requestSessionCheck}
            >
              {t("retry")}
            </button>
            {/* A full page load: it also works when the app itself is stuck. */}
            {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
            <a
              href="/explore"
              className="inline-flex min-h-11 items-center rounded-full border border-fbx-ink/30 px-5 font-semibold text-fbx-ink"
            >
              {t("openMap")}
            </a>
          </div>
        </div>
      ) : (
        <p role="status">{t("checkingSession")}</p>
      )}
    </div>
  );
}
