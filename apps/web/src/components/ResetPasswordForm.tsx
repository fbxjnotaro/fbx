"use client";

import { confirmPasswordReset, verifyPasswordResetCode } from "firebase/auth";
import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { AuthHoneypot } from "@/components/AuthHoneypot";
import { TurnstileWidget } from "@/components/TurnstileWidget";
import { usePublicFormGuard } from "@/hooks/use-public-form-guard";
import { FormEvent, useEffect, useState } from "react";
import { PasswordField } from "@/components/PasswordField";
import { getAuthErrorKey } from "@/lib/auth-errors";
import { getFirebaseAuth } from "@/lib/firebase";

const MIN_PASSWORD_LENGTH = 6;

export function ResetPasswordForm() {
  const t = useTranslations("auth");
  const tCommon = useTranslations("common");
  const searchParams = useSearchParams();

  const oobCode = searchParams.get("oobCode") ?? searchParams.get("code");
  const mode = searchParams.get("mode");

  const canVerify =
    Boolean(oobCode) && (mode === "resetPassword" || mode === null);

  const [emailHint, setEmailHint] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [verifying, setVerifying] = useState(canVerify);
  const [verifyFailed, setVerifyFailed] = useState(false);
  const [done, setDone] = useState(false);
  const { honeypot, setHoneypot, setTurnstileToken, guardBeforeSubmit } =
    usePublicFormGuard();

  useEffect(() => {
    if (!oobCode || !canVerify) {
      return;
    }

    let cancelled = false;
    verifyPasswordResetCode(getFirebaseAuth(), oobCode)
      .then((email) => {
        if (!cancelled) {
          setEmailHint(email);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setVerifyFailed(true);
          const key = getAuthErrorKey(err);
          setError(
            key ? t(key as "errors.invalidResetLink") : t("errors.invalidResetLink"),
          );
        }
      })
      .finally(() => {
        if (!cancelled) {
          setVerifying(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [oobCode, canVerify, t]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (!oobCode) {
      setError(t("errors.invalidResetLink"));
      return;
    }

    if (password.length < MIN_PASSWORD_LENGTH) {
      setError(t("errors.passwordMin", { min: MIN_PASSWORD_LENGTH }));
      return;
    }

    if (password !== confirmPassword) {
      setError(t("errors.passwordMismatch"));
      return;
    }

    const guardError = await guardBeforeSubmit();
    if (guardError) {
      setError(guardError);
      return;
    }

    setLoading(true);
    try {
      await confirmPasswordReset(getFirebaseAuth(), oobCode, password);
      setDone(true);
    } catch (err) {
      const key = getAuthErrorKey(err);
      setError(key ? t(key as "errors.resetFailed") : t("errors.resetFailed"));
    } finally {
      setLoading(false);
    }
  }

  if (verifying) {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md text-center text-white/80">
        {tCommon("pleaseWait")}
      </div>
    );
  }

  if (!canVerify || verifyFailed) {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
        <h1 className="mb-4 text-2xl font-bold text-white">{t("resetTitle")}</h1>
        <p className="mb-6 text-sm text-red-300" role="alert">
          {error ?? t("errors.invalidResetLink")}
        </p>
        <Link href="/forgot-password" className="text-fbx-primary hover:underline">
          {t("requestNewLink")}
        </Link>
        <span className="mx-2 text-white/40">·</span>
        <Link href="/login" className="text-fbx-primary hover:underline">
          {t("backToLogin")}
        </Link>
      </div>
    );
  }

  if (done) {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
        <h1 className="mb-4 text-2xl font-bold text-white">{t("resetTitle")}</h1>
        <p className="mb-6 text-sm text-green-200" role="status">
          {t("resetSuccess")}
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
      <h1 className="mb-2 text-2xl font-bold text-white">{t("resetTitle")}</h1>
      {emailHint && (
        <p className="mb-6 text-sm text-white/70">{t("resetForEmail", { email: emailHint })}</p>
      )}
      <form onSubmit={onSubmit} className="relative space-y-4" noValidate>
        <AuthHoneypot value={honeypot} onChange={setHoneypot} />
        <label className="block text-sm text-white/80">
          {t("newPassword")}
          <PasswordField
            name="password"
            autoComplete="new-password"
            minLength={MIN_PASSWORD_LENGTH}
            value={password}
            onChange={setPassword}
          />
          <span className="mt-1 block text-xs text-white/50">
            {t("passwordMinHint", { min: MIN_PASSWORD_LENGTH })}
          </span>
        </label>
        <label className="block text-sm text-white/80">
          {t("confirmPassword")}
          <PasswordField
            name="confirmPassword"
            autoComplete="new-password"
            minLength={MIN_PASSWORD_LENGTH}
            value={confirmPassword}
            onChange={setConfirmPassword}
          />
        </label>
        {error && (
          <p className="text-sm text-red-300" role="alert">
            {error}
          </p>
        )}
        <TurnstileWidget onTokenChange={setTurnstileToken} />
        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-fbx-primary py-2.5 font-semibold text-white hover:bg-fbx-primary/90 disabled:opacity-60"
        >
          {loading ? tCommon("pleaseWait") : t("setNewPassword")}
        </button>
      </form>
    </div>
  );
}
