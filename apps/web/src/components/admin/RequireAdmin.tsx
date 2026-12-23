"use client";

import { useTranslations } from "next-intl";
import { useEffect, type ReactNode } from "react";
import { Link, useRouter } from "@/i18n/navigation";
import { logout } from "@/lib/auth-api";
import { useAuthState } from "@/hooks/use-auth-state";
import styles from "./admin.module.css";

export function RequireAdmin({ children }: { children: ReactNode }) {
  const auth = useAuthState();
  const router = useRouter();
  const t = useTranslations("admin");

  useEffect(() => {
    if (auth.status === "signedOut") {
      router.replace("/login");
    }
  }, [auth.status, router]);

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
