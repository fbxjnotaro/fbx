"use client";

import { sendUserVerificationEmail } from "@/lib/email-verification";
import { getFirebaseAuth } from "@/lib/firebase";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { signOut } from "firebase/auth";

type VerifyEmailPendingProps = {
  email: string;
  onVerified: () => void | Promise<void>;
};

export function VerifyEmailPending({ email, onVerified }: VerifyEmailPendingProps) {
  const t = useTranslations("auth");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function resend() {
    setError(null);
    setMessage(null);
    const user = getFirebaseAuth().currentUser;
    if (!user) {
      setError(t("errors.emailNotVerified"));
      return;
    }
    setLoading(true);
    try {
      await sendUserVerificationEmail(user);
      setMessage(t("verificationResent"));
    } catch {
      setError(t("errors.verificationSendFailed"));
    } finally {
      setLoading(false);
    }
  }

  async function checkVerified() {
    setError(null);
    setMessage(null);
    setLoading(true);
    try {
      const user = getFirebaseAuth().currentUser;
      if (!user) {
        setError(t("errors.emailNotVerified"));
        return;
      }
      await user.reload();
      if (user.emailVerified) {
        await onVerified();
        return;
      }
      setError(t("errors.emailNotVerified"));
    } catch {
      setError(t("errors.emailNotVerified"));
    } finally {
      setLoading(false);
    }
  }

  async function signOutAndBack() {
    await signOut(getFirebaseAuth());
    window.location.href = "/login";
  }

  return (
    <div className="w-full rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md">
      <h1 className="mb-2 text-2xl font-bold text-white">{t("verifyEmailTitle")}</h1>
      <p className="mb-4 text-sm text-white/70">{t("verifyEmailIntro", { email })}</p>
      <p className="mb-2 text-sm text-green-200">{t("verifyEmailSent")}</p>
      <p className="mb-6 text-xs text-white/50">{t("verifyEmailCheckSpam")}</p>
      {message && (
        <p className="mb-4 text-sm text-green-200" role="status">
          {message}
        </p>
      )}
      {error && (
        <p className="mb-4 text-sm text-red-300" role="alert">
          {error}
        </p>
      )}
      <div className="space-y-3">
        <button
          type="button"
          disabled={loading}
          onClick={() => void checkVerified()}
          className="w-full rounded-lg bg-fbx-primary py-2.5 font-semibold text-white hover:bg-fbx-primary/90 disabled:opacity-60"
        >
          {loading ? t("checkingVerification") : t("iVerified")}
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => void resend()}
          className="w-full rounded-lg border border-white/30 py-2.5 text-sm text-white hover:bg-white/10 disabled:opacity-60"
        >
          {t("resendVerification")}
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => void signOutAndBack()}
          className="w-full text-sm text-white/60 hover:text-white"
        >
          {t("backToLogin")}
        </button>
      </div>
    </div>
  );
}
