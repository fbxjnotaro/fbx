"use client";

import type { User } from "firebase/auth";
import { useTranslations } from "next-intl";
import { createContext, useContext, useEffect, type ReactNode } from "react";
import { useAuthState } from "@/hooks/use-auth-state";
import { useRouter } from "@/i18n/navigation";

const SessionUserContext = createContext<User | null>(null);

/** Signed-in Firebase user, or null in the local dev preview without Firebase config. */
export function useSessionUser(): User | null {
  return useContext(SessionUserContext);
}

const allowDevPreview = process.env.NODE_ENV === "development";

export function RequireAuth({ children }: { children: ReactNode }) {
  const auth = useAuthState();
  const router = useRouter();
  const t = useTranslations("appShell");

  const allowed =
    auth.status === "signedIn" ||
    (auth.status === "unconfigured" && allowDevPreview);
  const mustLeave =
    auth.status === "signedOut" ||
    (auth.status === "unconfigured" && !allowDevPreview);

  useEffect(() => {
    if (mustLeave) {
      router.replace("/login");
    }
  }, [mustLeave, router]);

  if (!allowed) {
    return (
      <div
        className="grid min-h-dvh place-items-center bg-[#f7f6f4] text-sm text-[#59665d]"
        role="status"
      >
        {t("checkingSession")}
      </div>
    );
  }

  return (
    <SessionUserContext.Provider
      value={auth.status === "signedIn" ? auth.user : null}
    >
      {children}
    </SessionUserContext.Provider>
  );
}
