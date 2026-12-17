"use client";

import { applyEmailVerificationCode } from "@/lib/email-verification";
import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

export function VerifyEmailLinkHandler() {
  const t = useTranslations("auth");
  const searchParams = useSearchParams();
  const oobCode = searchParams.get("oobCode") ?? searchParams.get("code");
  const mode = searchParams.get("mode");

  const shouldApply =
    Boolean(oobCode) && (mode === "verifyEmail" || mode === null);

  const [status, setStatus] = useState<"idle" | "working" | "ok" | "error">(
    shouldApply ? "working" : "error",
  );

  useEffect(() => {
    if (!oobCode || !shouldApply) {
      return;
    }

    let cancelled = false;

    applyEmailVerificationCode(oobCode)
      .then(() => {
        if (!cancelled) {
          setStatus("ok");
        }
      })
      .catch(() => {
        if (!cancelled) {
          setStatus("error");
        }
      });

    return () => {
      cancelled = true;
    };
  }, [oobCode, shouldApply]);

  if (status === "working") {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 text-center text-white/80">
        {t("checkingVerification")}
      </div>
    );
  }

  if (status === "ok") {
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
