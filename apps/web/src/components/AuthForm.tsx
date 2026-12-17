"use client";

import {
  createUserWithEmailAndPassword,
  GoogleAuthProvider,
  signInWithEmailAndPassword,
  signInWithPopup,
} from "firebase/auth";
import { AuthHoneypot } from "@/components/AuthHoneypot";
import { TurnstileWidget } from "@/components/TurnstileWidget";
import { useAuthState } from "@/hooks/use-auth-state";
import { usePublicFormGuard } from "@/hooks/use-public-form-guard";
import { Link, useRouter } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { FormEvent, useEffect, useState } from "react";
import { PasswordField } from "@/components/PasswordField";
import { getAuthErrorKey } from "@/lib/auth-errors";
import { getFirebaseAuth } from "@/lib/firebase";
import {
  sendUserVerificationEmail,
  userNeedsEmailVerification,
} from "@/lib/email-verification";
import { VerifyEmailPending } from "@/components/VerifyEmailPending";

type Mode = "login" | "signup";

const MIN_PASSWORD_LENGTH = 6;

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
  const [errorKey, setErrorKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { honeypot, setHoneypot, setTurnstileToken, guardBeforeSubmit } =
    usePublicFormGuard();
  const [pendingVerifyEmail, setPendingVerifyEmail] = useState<string | null>(
    null,
  );
  const router = useRouter();
  const authState = useAuthState();

  useEffect(() => {
    if (authState.status === "signedIn") {
      router.replace("/explore");
    }
  }, [authState.status, router]);

  function enterMapHome() {
    router.replace("/explore");
  }

  async function requireVerifiedOrPending(): Promise<boolean> {
    const auth = getFirebaseAuth();
    const user = auth.currentUser;
    if (!user) {
      return false;
    }
    await user.reload();
    if (userNeedsEmailVerification(user)) {
      setPendingVerifyEmail(user.email ?? email);
      return false;
    }
    return true;
  }

  async function afterEmailPasswordAuth(isNewSignup: boolean) {
    const auth = getFirebaseAuth();
    const user = auth.currentUser;
    if (!user) {
      return;
    }
    if (isNewSignup) {
      try {
        await sendUserVerificationEmail(user);
      } catch {
        setError(t("errors.verificationSendFailed"));
        return;
      }
    }
    if (!(await requireVerifiedOrPending())) {
      return;
    }
    enterMapHome();
  }

  function validateSignupFields(): string | null {
    if (password.length < MIN_PASSWORD_LENGTH) {
      return t("errors.passwordMin", { min: MIN_PASSWORD_LENGTH });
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
    setErrorKey(null);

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
      const auth = getFirebaseAuth();
      if (mode === "login") {
        await signInWithEmailAndPassword(auth, normalizedEmail, password);
      } else {
        await createUserWithEmailAndPassword(auth, normalizedEmail, password);
      }
      await afterEmailPasswordAuth(isSignup);
    } catch (err) {
      console.error("Email sign-in flow:", err);
      const key = getAuthErrorKey(err);
      if (key) {
        setErrorKey(key);
        setError(t(key as "errors.loginFailed"));
      } else {
        setErrorKey(null);
        setError(
          mode === "login" ? t("errors.loginFailed") : t("errors.signUpFailed"),
        );
      }
    } finally {
      setLoading(false);
    }
  }

  function setAuthError(err: unknown, fallbackKey: "errors.loginFailed" | "errors.googleFailed") {
    const key = getAuthErrorKey(err);
    if (key) {
      setErrorKey(key);
      setError(t(key as typeof fallbackKey));
      return;
    }
    if (err instanceof Error && err.message) {
      setErrorKey(null);
      setError(err.message);
      return;
    }
    setErrorKey(null);
    setError(t(fallbackKey));
  }

  async function onGoogle() {
    setError(null);
    setErrorKey(null);
    if (isSignup && !acceptedTerms) {
      setError(t("errors.termsRequired"));
      return;
    }

    const guardError = await guardBeforeSubmit();
    if (guardError) {
      setError(guardError);
      return;
    }

    setLoading(true);
    try {
      await signInWithPopup(getFirebaseAuth(), new GoogleAuthProvider());
      enterMapHome();
    } catch (err) {
      console.error("Google sign-in flow:", err);
      setAuthError(err, "errors.googleFailed");
    } finally {
      setLoading(false);
    }
  }

  if (pendingVerifyEmail) {
    return (
      <VerifyEmailPending email={pendingVerifyEmail} onVerified={enterMapHome} />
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
            minLength={MIN_PASSWORD_LENGTH}
            value={password}
            onChange={setPassword}
          />
          <span className="mt-1 block text-xs text-white/50">
            {t("passwordMinHint", { min: MIN_PASSWORD_LENGTH })}
          </span>
        </label>
        {isSignup && (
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
            {isSignup && errorKey === "errors.emailInUse" && (
              <>
                {" "}
                <Link href="/login" className="underline hover:text-white">
                  {tCommon("logIn")}
                </Link>
              </>
            )}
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
      <button
        type="button"
        onClick={onGoogle}
        disabled={loading}
        className="mt-3 w-full rounded-lg border border-white/30 py-2.5 text-sm text-white hover:bg-white/10 disabled:opacity-60"
      >
        {t("continueGoogle")}
      </button>
      <p
        className={`mt-3 text-center text-xs text-white/50 ${isSignup ? "" : "invisible"}`}
        aria-hidden={!isSignup}
      >
        {t("googleSignUpNote")}
      </p>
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
