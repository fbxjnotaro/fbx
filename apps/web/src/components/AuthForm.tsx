"use client";

import { AuthHoneypot } from "@/components/AuthHoneypot";
import { TurnstileWidget } from "@/components/TurnstileWidget";
import { useAuthState } from "@/hooks/use-auth-state";
import { usePublicFormGuard } from "@/hooks/use-public-form-guard";
import { Link, useRouter } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { FormEvent, useEffect, useState } from "react";
import { PasswordField } from "@/components/PasswordField";
import {
  PASSWORD_MIN_LENGTH,
  authErrorKey,
  isEmailNotVerified,
  login,
  register,
} from "@/lib/auth-api";
import { pathAfterLogin } from "@/lib/plus/return-to";
import { VerifyEmailPending } from "@/components/VerifyEmailPending";
import {
  GoogleAuthPanel,
  type GoogleAuthPanelKind,
} from "@/components/GoogleAuthPanel";

type Mode = "login" | "signup";

function normalizeEmail(value: string): string {
  return value.trim().toLowerCase();
}

export function AuthForm({ mode }: { mode: Mode }) {
  const isSignup = mode === "signup";
  const t = useTranslations("auth");
  const tCommon = useTranslations("common");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { honeypot, setHoneypot, setTurnstileToken, guardBeforeSubmit } =
    usePublicFormGuard();
  const [pendingVerifyEmail, setPendingVerifyEmail] = useState<string | null>(
    null,
  );
  const [googlePanel, setGooglePanel] = useState<GoogleAuthPanelKind>("button");
  const googleCompletionPending =
    googlePanel === "signup" || googlePanel === "link";
  const router = useRouter();
  const authState = useAuthState();

  useEffect(() => {
    if (authState.status === "signedIn") {
      router.replace(pathAfterLogin());
    }
  }, [authState.status, router]);

  async function logInAndEnter(normalizedEmail: string) {
    await login(normalizedEmail, password);
    router.replace(pathAfterLogin());
  }

  function validateSignupFields(): string | null {
    if (password.length < PASSWORD_MIN_LENGTH) {
      return t("errors.passwordMin", { min: PASSWORD_MIN_LENGTH });
    }
    if (password !== confirmPassword) {
      return t("errors.passwordMismatch");
    }
    if (!acceptedTerms) {
      return t("errors.termsRequired");
    }
    return null;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    const normalizedEmail = normalizeEmail(email);
    if (!normalizedEmail) {
      setError(t("errors.emailRequired"));
      return;
    }

    if (isSignup) {
      const validationError = validateSignupFields();
      if (validationError) {
        setError(validationError);
        return;
      }
    }

    const guardError = await guardBeforeSubmit();
    if (guardError) {
      setError(guardError);
      return;
    }

    setLoading(true);
    try {
      if (isSignup) {
        await register(normalizedEmail, password);
        setPendingVerifyEmail(normalizedEmail);
      } else {
        await logInAndEnter(normalizedEmail);
      }
    } catch (err) {
      if (isEmailNotVerified(err)) {
        setPendingVerifyEmail(normalizedEmail);
        return;
      }
      const key = authErrorKey(err);
      setError(
        key
          ? t(key as "errors.loginFailed")
          : t(isSignup ? "errors.signUpFailed" : "errors.loginFailed"),
      );
    } finally {
      setLoading(false);
    }
  }

  if (pendingVerifyEmail) {
    return (
      <VerifyEmailPending
        email={pendingVerifyEmail}
        onContinue={() => logInAndEnter(pendingVerifyEmail)}
        onBack={() => {
          setPendingVerifyEmail(null);
          router.replace("/login");
        }}
      />
    );
  }

  return (
    <div
      className={`w-full rounded-2xl border border-white/10 bg-black/40 p-8 backdrop-blur-md ${
        isSignup ? "" : "min-h-[32rem]"
      }`}
    >
      <h1 className="mb-6 text-2xl font-bold text-white">
        {mode === "login" ? t("logInTitle") : t("signUpTitle")}
      </h1>
      <GoogleAuthPanel
        onError={setError}
        panel={googlePanel}
        onPanelChange={setGooglePanel}
      />
      {googleCompletionPending && error && (
        <p className="mb-4 text-sm text-red-300" role="alert">
          {error}
        </p>
      )}
      {!googleCompletionPending && (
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
          <label className="block text-sm text-white/80">
            <span className="flex items-center justify-between gap-2">
              <span>{t("password")}</span>
              {mode === "login" && (
                <Link
                  href="/forgot-password"
                  className="text-xs font-normal text-fbx-primary hover:underline"
                >
                  {t("forgotPassword")}
                </Link>
              )}
            </span>
            <PasswordField
              name="password"
              autoComplete={isSignup ? "new-password" : "current-password"}
              minLength={PASSWORD_MIN_LENGTH}
              value={password}
              onChange={setPassword}
            />
            <span className="mt-1 block text-xs text-white/50">
              {t("passwordMinHint", { min: PASSWORD_MIN_LENGTH })}
            </span>
          </label>
          {isSignup && (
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
          )}
          {isSignup && (
            <label className="flex cursor-pointer items-start gap-3 text-sm text-white/80">
              <input
                type="checkbox"
                checked={acceptedTerms}
                onChange={(e) => setAcceptedTerms(e.target.checked)}
                className="mt-1 h-4 w-4 shrink-0 rounded border-white/30 accent-fbx-primary"
              />
              <span>
                {t("termsAgreeLead")}{" "}
                <Link
                  href="/terms"
                  className="text-fbx-primary hover:underline"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t("termsLink")}
                </Link>
                ,{" "}
                <Link
                  href="/privacy"
                  className="text-fbx-primary hover:underline"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t("privacyLink")}
                </Link>
                , {t("termsAgreeAnd")}{" "}
                <Link
                  href="/cookies"
                  className="text-fbx-primary hover:underline"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t("cookiesLink")}
                </Link>
                .
              </span>
            </label>
          )}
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
            {loading
              ? tCommon("pleaseWait")
              : mode === "login"
                ? tCommon("logIn")
                : tCommon("signUp")}
          </button>
        </form>
      )}
      <p className="mt-6 text-center text-sm text-white/70">
        {mode === "login" ? (
          <>
            {t("noAccount")}{" "}
            <Link href="/signup" className="text-fbx-primary hover:underline">
              {tCommon("signUp")}
            </Link>
          </>
        ) : (
          <>
            {t("hasAccount")}{" "}
            <Link href="/login" className="text-fbx-primary hover:underline">
              {tCommon("logIn")}
            </Link>
          </>
        )}
      </p>
    </div>
  );
}
