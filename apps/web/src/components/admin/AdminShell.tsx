"use client";

import Image from "next/image";
import { useLocale, useTranslations } from "next-intl";
import { useState, type ReactNode } from "react";
import { Link, usePathname } from "@/i18n/navigation";
import { LOCALE_COOKIE, LOCALE_OPTIONS, type AppLocale } from "@/i18n/routing";
import { useAuthState } from "@/hooks/use-auth-state";
import { useSignOut } from "@/hooks/use-sign-out";
import styles from "./admin.module.css";

const SECTIONS = [
  { id: "overview", href: "/adminx7ua" },
  { id: "events", href: "/adminx7ua/events" },
  { id: "fotos", href: "/adminx7ua/fotos" },
  { id: "team", href: "/adminx7ua/team" },
  { id: "konten", href: "/adminx7ua/konten" },
  { id: "crm", href: "/adminx7ua/crm" },
  { id: "produkte", href: "/adminx7ua/produkte" },
] as const;

function sectionFromPath(pathname: string): (typeof SECTIONS)[number]["id"] {
  const match = SECTIONS.find(
    (section) => section.href !== "/adminx7ua" && pathname.startsWith(section.href),
  );
  return match?.id ?? "overview";
}

export function AdminShell({ children }: { children: ReactNode }) {
  const t = useTranslations("admin");
  const locale = useLocale() as AppLocale;
  const pathname = usePathname();
  const tShell = useTranslations("appShell");
  const { signOut, status: signOutStatus } = useSignOut();
  const auth = useAuthState();
  const [open, setOpen] = useState(false);
  const active = sectionFromPath(pathname);
  const email = auth.status === "signedIn" ? auth.user.email : null;

  return (
    <div className={styles.shell}>
      <div className={styles.shellInner}>
        <aside className={styles.aside}>
          <div className={styles.brandRow}>
            <Link href="/adminx7ua" className={styles.brand}>
              <Image
                src="/logo-lockup-on-light.svg"
                alt={t("brand")}
                width={140}
                height={36}
                unoptimized
              />
              <span className={styles.badge}>{t("area")}</span>
            </Link>
            <button
              type="button"
              className={styles.menuButton}
              aria-expanded={open}
              onClick={() => setOpen((value) => !value)}
            >
              {t("menu")}
            </button>
          </div>
          <nav className={styles.nav} data-open={open} aria-label={t("navLabel")}>
            <ul className={styles.navList}>
              {SECTIONS.map((section) => (
                <li key={section.id}>
                  <Link
                    href={section.href}
                    aria-current={section.id === active ? "page" : undefined}
                    className={styles.navLink}
                    onClick={() => setOpen(false)}
                  >
                    {t(`nav.${section.id}`)}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </aside>
        <div className={styles.mainCol}>
          <header className={styles.header}>
            <div className={styles.headerInner}>
              <p className={styles.headerTitle}>{t(`nav.${active}`)}</p>
              <div className={styles.headerMeta}>
                {email && (
                  <span className={styles.email}>
                    <strong>{email}</strong>
                    <span>{t("roleAdmin")}</span>
                  </span>
                )}
                <label className={styles.field}>
                  <span className="sr-only">{t("language")}</span>
                  <select
                    value={locale}
                    aria-label={t("language")}
                    onChange={(event) => {
                      const next = event.target.value as AppLocale;
                      document.cookie = `${LOCALE_COOKIE}=${next};path=/;max-age=31536000;samesite=lax`;
                      window.location.assign(pathname);
                    }}
                  >
                    {LOCALE_OPTIONS.map((option) => (
                      <option key={option.code} value={option.code}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  className={styles.signOut}
                  disabled={signOutStatus === "working"}
                  onClick={() => void signOut()}
                >
                  {t("signOut")}
                </button>
                {signOutStatus === "failed" && <span role="alert">{tShell("signOutFailed")}</span>}
              </div>
            </div>
          </header>
          <div className={styles.content}>{children}</div>
        </div>
      </div>
    </div>
  );
}
