"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, type ReactNode } from "react";
import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { logout } from "@/lib/auth-api";
import { useAuthState } from "@/hooks/use-auth-state";
import { forgetReturn, rememberReturn } from "@/lib/plus/return-to";
import styles from "./admin.module.css";

export function RequireAdmin({ children }: { children: ReactNode }) {
  const auth = useAuthState();
  const router = useRouter();
  const pathname = usePathname();
  const wasSignedIn = useRef(false);
  const t = useTranslations("admin");

  useEffect(() => {
    if (auth.status === "signedIn") {
      wasSignedIn.current = true;
      forgetReturn();
    } else if (auth.status === "signedOut") {
      // Not after signing out here: the next account may not be an Admin.
      if (!wasSignedIn.current) {
        rememberReturn(pathname);
      }
      router.replace("/login");
    }
  }, [auth.status, pathname, router]);

  if (auth.status === "checking" || auth.status === "signedOut") {
    return (
      <div className={styles.gate} role="status">
        {t("checking")}
      </div>
    );
  }

  if (auth.user.role !== "admin") {
    return (
      <div className={styles.gate}>
        <div className={styles.gateCard}>
          <h1>{t("noAccessTitle")}</h1>
          <p>{t("noAccessText", { email: auth.user.email ?? "" })}</p>
          <button
            type="button"
            className={styles.button}
            onClick={() => {
              void logout().then(() => router.replace("/login"));
            }}
          >
            {t("signOut")}
          </button>
          <p>
            <Link href="/explore">{t("backToApp")}</Link>
          </p>
        </div>
      </div>
    );
  }

  return children;
}
