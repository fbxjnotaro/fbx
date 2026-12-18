"use client";

import { useHashToken } from "@/hooks/use-hash-token";
import { verifyEmail } from "@/lib/auth-api";
import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

export function VerifyEmailLinkHandler() {
  const t = useTranslations("auth");
  const token = useHashToken();
  const [result, setResult] = useState<"ok" | "error" | null>(null);
  // The link works once, so a Strict Mode effect re-run must not spend it a second time.
  const sentToken = useRef<string | null>(null);

  useEffect(() => {
    if (!token || sentToken.current === token) {
      return;
    }
    sentToken.current = token;
    verifyEmail(token).then(
      () => setResult("ok"),
      () => setResult("error"),
    );
  }, [token]);

  if (token === undefined || (token && result === null)) {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 text-center text-white/80">
        {t("checkingVerification")}
      </div>
    );
  }

  if (result === "ok") {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
        <h1 className="mb-4 text-2xl font-bold text-white">{t("verifyEmailTitle")}</h1>
        <p className="mb-6 text-sm text-green-200" role="status">
          {t("verifyEmailSuccess")}
        </p>
        <Link
          href="/login"
          className="inline-block w-full rounded-lg bg-fbx-primary py-2.5 text-center font-semibold text-white hover:bg-fbx-primary/90"
        >
          {t("backToLogin")}
        </Link>
      </div>
    );
  }

  return (
    <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
      <h1 className="mb-4 text-2xl font-bold text-white">{t("verifyEmailTitle")}</h1>
      <p className="mb-6 text-sm text-red-300" role="alert">
        {t("errors.verifyEmailLinkInvalid")}
      </p>
      <Link href="/login" className="text-fbx-primary hover:underline">
        {t("backToLogin")}
      </Link>
    </div>
  );
}
