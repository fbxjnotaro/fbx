"use client";

import { useTranslations } from "next-intl";
import { createContext, useContext, useEffect, type ReactNode } from "react";
import { useAuthState } from "@/hooks/use-auth-state";
import { usePathname, useRouter } from "@/i18n/navigation";
import type { SessionUser } from "@/lib/auth-api";
import { forgetReturn, rememberReturn } from "@/lib/plus/return-to";

const SessionUserContext = createContext<SessionUser | null>(null);

/** Signed-in Core user, or null in local/demo guest preview. */
export function useSessionUser(): SessionUser | null {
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

  const pathname = usePathname();

  // fbx Plus and selling belong to an account, so their pages have no guest preview.
  const previewable =
    allowDevPreview &&
    !pathname.startsWith("/plus") &&
    !pathname.startsWith("/sell") &&
    !pathname.startsWith("/tickets") &&
    !pathname.startsWith("/orders");
  const allowed = auth.status === "signedIn" || (previewable && auth.status === "signedOut");
  const mustLeave = !previewable && auth.status === "signedOut";

  useEffect(() => {
    if (mustLeave) {
      rememberReturn(pathname + (pathname === "/plus" ? "" : window.location.search));
      router.replace("/login");
    } else if (
      allowed &&
      (pathname.startsWith("/plus") || pathname.startsWith("/tickets") || pathname.startsWith("/orders"))
    ) {
      forgetReturn();
    }
  }, [mustLeave, allowed, pathname, router]);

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
