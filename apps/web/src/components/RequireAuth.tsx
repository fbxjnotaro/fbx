"use client";

import type { User } from "firebase/auth";
import { useTranslations } from "next-intl";
import { createContext, useContext, useEffect, type ReactNode } from "react";
import { useAuthState } from "@/hooks/use-auth-state";
import { useRouter } from "@/i18n/navigation";

const SessionUserContext = createContext<User | null>(null);

/** Signed-in Firebase user, or null in local/demo guest preview. */
export function useSessionUser(): User | null {
  return useContext(SessionUserContext);
}

/**
 * Local/demo only. `next build` inlines NODE_ENV as production, so the Docker
 * stack also accepts NEXT_PUBLIC_ALLOW_DEV_PREVIEW=1 (compose / .env.local).
 * Do not set that flag on Contabo staging/prod.
 */
const allowDevPreview =
  process.env.NODE_ENV === "development" ||
  process.env.NEXT_PUBLIC_ALLOW_DEV_PREVIEW === "1";

export function RequireAuth({ children }: { children: ReactNode }) {
  const auth = useAuthState();
  const router = useRouter();
  const t = useTranslations("appShell");

  const allowed =
    auth.status === "signedIn" ||
    (allowDevPreview &&
      (auth.status === "unconfigured" || auth.status === "signedOut"));
  const mustLeave =
    !allowDevPreview &&
    (auth.status === "signedOut" || auth.status === "unconfigured");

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
