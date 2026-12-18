"use client";

import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { AuthHoneypot } from "@/components/AuthHoneypot";
import { TurnstileWidget } from "@/components/TurnstileWidget";
import { useHashToken } from "@/hooks/use-hash-token";
import { usePublicFormGuard } from "@/hooks/use-public-form-guard";
import { FormEvent, useState } from "react";
import { PasswordField } from "@/components/PasswordField";
import { PASSWORD_MIN_LENGTH, authErrorKey, confirmPasswordReset } from "@/lib/auth-api";

export function ResetPasswordForm() {
  const t = useTranslations("auth");
  const tCommon = useTranslations("common");
  const token = useHashToken();

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [linkInvalid, setLinkInvalid] = useState(false);
  const [loading, setLoading] = useState(false);
  const [done, setDone] = useState(false);
  const { honeypot, setHoneypot, setTurnstileToken, guardBeforeSubmit } =
    usePublicFormGuard();

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (password.length < PASSWORD_MIN_LENGTH) {
      setError(t("errors.passwordMin", { min: PASSWORD_MIN_LENGTH }));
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
      await confirmPasswordReset(token!, password);
      setDone(true);
    } catch (err) {
      const key = authErrorKey(err);
      setLinkInvalid(key === "errors.invalidResetLink");
      setError(key ? t(key as "errors.resetFailed") : t("errors.resetFailed"));
    } finally {
      setLoading(false);
    }
  }

  if (token === undefined) {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md text-center text-white/80">
        {tCommon("pleaseWait")}
      </div>
    );
  }

  if (token === null || linkInvalid) {
    return (
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
        <h1 className="mb-4 text-2xl font-bold text-white">{t("resetTitle")}</h1>
        <p className="mb-6 text-sm text-red-300" role="alert">
          {t("errors.invalidResetLink")}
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
      <h1 className="mb-6 text-2xl font-bold text-white">{t("resetTitle")}</h1>
      <form onSubmit={onSubmit} className="relative space-y-4" noValidate>
        <AuthHoneypot value={honeypot} onChange={setHoneypot} />
        <label className="block text-sm text-white/80">
          {t("newPassword")}
          <PasswordField
            name="password"
            autoComplete="new-password"
            minLength={PASSWORD_MIN_LENGTH}
            value={password}
            onChange={setPassword}
          />
          <span className="mt-1 block text-xs text-white/50">
            {t("passwordMinHint", { min: PASSWORD_MIN_LENGTH })}
          </span>
        </label>
        <label className="block text-sm text-white/80">
          {t("confirmPassword")}
          <PasswordField
            name="confirmPassword"
            autoComplete="new-password"
            minLength={PASSWORD_MIN_LENGTH}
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
