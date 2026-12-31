"use client";

import { createContext, useContext, useEffect, type ReactNode } from "react";
import { SessionStatus } from "@/components/SessionStatus";
import { useAuthState } from "@/hooks/use-auth-state";
import { usePathname, useRouter } from "@/i18n/navigation";
import type { SessionUser } from "@/lib/auth-api";
import { forgetReturn, rememberReturn } from "@/lib/plus/return-to";

const SessionUserContext = createContext<SessionUser | null>(null);

/** Signed-in Core user, or null for a visitor on the map and in the local/demo preview. */
export function useSessionUser(): SessionUser | null {
  return useContext(SessionUserContext);
}

/** Pages that open again after a log in. */
const RETURN_PATHS = ["/plus", "/tickets", "/orders", "/events", "/dashboard"];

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
  const pathname = usePathname();

  // The map and the account tab are open to visitors, also while Core does not say who they are.
  const isOpen = pathname === "/explore" || pathname === "/profile";
  // These pages belong to an account, so they have no guest preview.
  const previewable =
    allowDevPreview &&
    !["/plus", "/sell", "/account", "/tickets", "/orders"].some((path) => pathname.startsWith(path));
  const allowed =
    auth.status === "signedIn" ||
    (isOpen && auth.status !== "checking") ||
    (previewable && auth.status === "signedOut");
  const mustLeave = !isOpen && !previewable && auth.status === "signedOut";

  useEffect(() => {
    if (mustLeave) {
      rememberReturn(pathname + (pathname === "/plus" ? "" : window.location.search));
      router.replace("/login");
    } else if (allowed && RETURN_PATHS.some((path) => pathname.startsWith(path))) {
      forgetReturn();
    }
  }, [mustLeave, allowed, pathname, router]);

  if (!allowed) {
    return <SessionStatus failed={auth.status === "failed"} />;
  }

  return (
    <SessionUserContext.Provider
      value={auth.status === "signedIn" ? auth.user : null}
    >
      {children}
    </SessionUserContext.Provider>
  );
}
