"use client";

import { sendPasswordResetEmail } from "firebase/auth";
import { Link } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { AuthHoneypot } from "@/components/AuthHoneypot";
import { TurnstileWidget } from "@/components/TurnstileWidget";
import { usePublicFormGuard } from "@/hooks/use-public-form-guard";
import { FormEvent, useState } from "react";
import { getAuthErrorKey } from "@/lib/auth-errors";
import { getFirebaseAuth } from "@/lib/firebase";
import { passwordResetContinueUrl } from "@/lib/password-reset";

const MIN_PASSWORD_LENGTH = 6;

function normalizeEmail(value: string): string {
  return value.trim().toLowerCase();
}

export function ForgotPasswordForm() {
  const t = useTranslations("auth");
  const tCommon = useTranslations("common");

  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [sent, setSent] = useState(false);
  const { honeypot, setHoneypot, setTurnstileToken, guardBeforeSubmit } =
    usePublicFormGuard();

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    const normalizedEmail = normalizeEmail(email);
    if (!normalizedEmail) {
      setError(t("errors.emailRequired"));
      return;
    }

    const guardError = await guardBeforeSubmit();
    if (guardError) {
      setError(guardError);
      return;
    }

    setLoading(true);
    try {
      await sendPasswordResetEmail(getFirebaseAuth(), normalizedEmail, {
        url: passwordResetContinueUrl(),
        handleCodeInApp: true,
      });
    } catch (err) {
      const key = getAuthErrorKey(err);
      if (key === "errors.tooManyRequests") {
        setError(t(key));
        return;
      }
      // Do not reveal whether the email exists.
    } finally {
      setSent(true);
      setLoading(false);
    }
  }

  return (
    <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
      <h1 className="mb-2 text-2xl font-bold text-white">{t("forgotTitle")}</h1>
      <p className="mb-6 text-sm text-white/70">{t("forgotIntro")}</p>

      {sent ? (
        <div className="space-y-4" role="status">
          <p className="text-sm text-green-200">{t("forgotEmailSent")}</p>
          <p className="text-sm text-white/60">{t("forgotCheckSpam")}</p>
          <Link
            href="/login"
            className="inline-block text-sm text-fbx-primary hover:underline"
          >
            {t("backToLogin")}
          </Link>
        </div>
      ) : (
        <form onSubmit={onSubmit} className="relative space-y-4" noValidate>
          <AuthHoneypot value={honeypot} onChange={setHoneypot} />
          <label className="block text-sm text-white/80">
            {t("email")}
            <input
              type="email"
              name="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-white/20 bg-white/10 px-3 py-2 text-white outline-none focus:border-fbx-primary"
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
            {loading ? tCommon("pleaseWait") : t("sendResetLink")}
          </button>
          <p className="text-center text-sm text-white/70">
            <Link href="/login" className="text-fbx-primary hover:underline">
              {t("backToLogin")}
            </Link>
          </p>
        </form>
      )}

      <p className="mt-4 text-center text-xs text-white/50">
        {t("passwordMinHint", { min: MIN_PASSWORD_LENGTH })}
      </p>
    </div>
  );
}
