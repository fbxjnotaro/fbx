"use client";

import { GoogleMark } from "@/components/GoogleMark";
import { PasswordField } from "@/components/PasswordField";
import { Link, useRouter } from "@/i18n/navigation";
import { authErrorKey } from "@/lib/auth-api";
import {
  completeGoogleSignup,
  fetchGooglePending,
  linkGoogle,
  readGoogleReturn,
  startGoogle,
} from "@/lib/google-auth";
import { pathAfterLogin } from "@/lib/plus/return-to";
import { useLocale, useTranslations } from "next-intl";
import { FormEvent, useEffect, useState } from "react";

export type GoogleAuthPanelKind = "button" | "signup" | "link";

export function GoogleAuthPanel({
  onError,
  panel,
  onPanelChange,
}: {
  onError: (message: string) => void;
  panel: GoogleAuthPanelKind;
  onPanelChange: (panel: GoogleAuthPanelKind) => void;
}) {
  const t = useTranslations("auth");
  const locale = useLocale();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [ticket, setTicket] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [acceptedTerms, setAcceptedTerms] = useState(false);

  useEffect(() => {
    const result = readGoogleReturn();
    if (!result) {
      return;
    }
    // AuthForm moves on as soon as Core confirms the session.
    if (result.status === "signed_in") {
      return;
    }
    if ((result.status === "signup" || result.status === "link_required") && result.ticket) {
      setTicket(result.ticket);
      void fetchGooglePending(result.ticket)
        .then((data) => {
          setName(data.name ?? "");
          setEmail(data.email ?? "");
          onPanelChange(data.outcome === "signup" ? "signup" : "link");
        })
        .catch((err: unknown) => {
          const key = authErrorKey(err);
          onError(key ? t(key as "errors.googleExpired") : t("errors.googleFailed"));
        });
      return;
    }
    const statusKey = `googleStatus.${result.status}` as "googleStatus.cancelled";
    onError(t(statusKey));
  }, [onError, onPanelChange, t]);

  async function onGoogle() {
    setBusy(true);
    try {
      await startGoogle(locale);
    } catch (err) {
      const key = authErrorKey(err);
      onError(key ? t(key as "errors.googleUnavailable") : t("errors.googleFailed"));
      setBusy(false);
    }
  }

  async function onSignup(e: FormEvent) {
    e.preventDefault();
    if (!ticket) {
      return;
    }
    if (!acceptedTerms) {
      onError(t("errors.termsRequired"));
      return;
    }
    setBusy(true);
    try {
      await completeGoogleSignup({
        ticket,
        name,
        email,
        accept_terms: true,
      });
      router.replace(pathAfterLogin());
    } catch (err) {
      const key = authErrorKey(err);
      onError(key ? t(key as "errors.signUpFailed") : t("errors.signUpFailed"));
    } finally {
      setBusy(false);
    }
  }

  async function onLink(e: FormEvent) {
    e.preventDefault();
    if (!ticket) {
      return;
    }
    setBusy(true);
    try {
      await linkGoogle({ ticket, email, password });
      router.replace(pathAfterLogin());
    } catch (err) {
      const key = authErrorKey(err);
      onError(key ? t(key as "errors.invalidCredential") : t("errors.loginFailed"));
    } finally {
      setBusy(false);
    }
  }

  if (panel === "signup") {
    return (
      <form onSubmit={onSignup} className="mb-6 space-y-4">
        <p className="text-sm text-white/80">{t("googleSignupIntro")}</p>
        <label className="block text-sm text-white/80">
          {t("googleName")}
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="mt-1 w-full rounded-lg border border-white/20 bg-white/10 px-3 py-2 text-white outline-none focus:border-fbx-primary"
          />
        </label>
        <label className="block text-sm text-white/80">
          {t("email")}
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-lg border border-white/20 bg-white/10 px-3 py-2 text-white outline-none focus:border-fbx-primary"
          />
        </label>
        <label className="flex cursor-pointer items-start gap-3 text-sm text-white/80">
          <input
            type="checkbox"
            checked={acceptedTerms}
            onChange={(e) => setAcceptedTerms(e.target.checked)}
            className="mt-1 h-4 w-4 shrink-0 rounded border-white/30 accent-fbx-primary"
          />
          <span>
            {t("termsAgreeLead")}{" "}
            <Link href="/terms" className="text-fbx-primary hover:underline" target="_blank">
              {t("termsLink")}
            </Link>
            ,{" "}
            <Link href="/privacy" className="text-fbx-primary hover:underline" target="_blank">
              {t("privacyLink")}
            </Link>
            , {t("termsAgreeAnd")}{" "}
            <Link href="/cookies" className="text-fbx-primary hover:underline" target="_blank">
              {t("cookiesLink")}
            </Link>
            .
          </span>
        </label>
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-lg bg-fbx-primary py-2.5 font-semibold text-white hover:bg-fbx-primary/90 disabled:opacity-60"
        >
          {busy ? t("googleWorking") : t("googleFinishSignup")}
        </button>
      </form>
    );
  }

  if (panel === "link") {
    return (
      <form onSubmit={onLink} className="mb-6 space-y-4">
        <p className="text-sm text-white/80">{t("googleLinkIntro")}</p>
        <label className="block text-sm text-white/80">
          {t("email")}
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-lg border border-white/20 bg-white/10 px-3 py-2 text-white outline-none focus:border-fbx-primary"
          />
        </label>
        <label className="block text-sm text-white/80">
          {t("password")}
          <PasswordField
            name="google-link-password"
            autoComplete="current-password"
            value={password}
            onChange={setPassword}
          />
        </label>
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-lg bg-fbx-primary py-2.5 font-semibold text-white hover:bg-fbx-primary/90 disabled:opacity-60"
        >
          {busy ? t("googleWorking") : t("googleFinishLink")}
        </button>
      </form>
    );
  }

  return (
    <div className="mb-6">
      <button
        type="button"
        onClick={() => void onGoogle()}
        disabled={busy}
        className="flex w-full items-center justify-center gap-3 rounded-lg bg-white py-2.5 font-semibold text-[#1F1F1F] ring-1 ring-[#747775] hover:bg-gray-50 disabled:opacity-60"
      >
        <GoogleMark />
        {busy ? t("googleWorking") : t("googleContinue")}
      </button>
      <p className="mt-4 text-center text-xs uppercase tracking-wide text-white/40">
        {t("googleOrEmail")}
      </p>
    </div>
  );
}
