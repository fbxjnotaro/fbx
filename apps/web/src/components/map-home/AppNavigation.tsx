"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { useEffect, useId, useRef, useState } from "react";
import { CookieSettingsControl } from "@/components/CookieSettingsControl";
import { useSessionUser } from "@/components/RequireAuth";
import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { useOffersPlus } from "@/lib/plus/use-offers-plus";
import { usePlusEnabled } from "@/lib/plus/use-plus-enabled";
import { logout, type SessionUser } from "@/lib/auth-api";
import styles from "./map-home.module.css";

const NAV_ITEMS = [
  { href: "/explore", labelKey: "nav.explore" },
  { href: "/events", labelKey: "nav.events" },
  { href: "/dashboard", labelKey: "nav.dashboard" },
] as const;

function initialsOf(user: SessionUser | null): string {
  const source = user?.display_name?.trim() || user?.email?.split("@")[0] || "";
  const parts = source.split(/[\s._-]+/).filter(Boolean);
  const initials = parts
    .slice(0, 2)
    .map((part) => part[0]!.toUpperCase())
    .join("");
  return initials || "·";
}

export function AppNavigation({ onOpenSettings }: { onOpenSettings?: () => void }) {
  const t = useTranslations("appShell");
  const tHeader = useTranslations("header");
  const pathname = usePathname();
  const offersPlus = useOffersPlus(useSessionUser() !== null, pathname);

  return (
    <header className={styles.header}>
      <Link href="/explore" className={styles.brand}>
        <Image
          src="/logo-lockup-on-light.svg"
          alt={tHeader("logoAlt")}
          width={152}
          height={39}
          className={styles.brandLogo}
          unoptimized
          priority
        />
      </Link>
      <nav aria-label={t("nav.label")} className={styles.navLinks}>
        {NAV_ITEMS.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={styles.navLink}
            aria-current={
              pathname === item.href || pathname.startsWith(`${item.href}/`) ? "page" : undefined
            }
          >
            {t(item.labelKey)}
          </Link>
        ))}
        {offersPlus && (
          <Link href="/pricing" className={styles.navLink}>
            {tHeader("pricing")}
          </Link>
        )}
      </nav>
      <div className={styles.headerActions}>
        <CookieSettingsControl
          className={styles.cookiesControl}
        />
        <ProfileMenu onOpenSettings={onOpenSettings} />
      </div>
    </header>
  );
}

function ProfileMenu({ onOpenSettings }: { onOpenSettings?: () => void }) {
  const t = useTranslations("appShell.profile");
  const user = useSessionUser();
  const plusEnabled = usePlusEnabled();
  const router = useRouter();
  const menuId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) {
      return;
    }
    function onPointerDown(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <div ref={rootRef} className={styles.profile}>
      <button
        type="button"
        className={styles.avatar}
        aria-label={t("label")}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((value) => !value)}
      >
        {initialsOf(user)}
      </button>
      {open && (
        <div id={menuId} role="menu" className={styles.menu}>
          <div className={styles.menuEmail}>{user?.email ?? t("devPreview")}</div>
          {onOpenSettings && (
            <button
              type="button"
              role="menuitem"
              className={styles.menuItem}
              onClick={() => {
                setOpen(false);
                onOpenSettings();
              }}
            >
              {t("settings")}
            </button>
          )}
          {user && plusEnabled && (
            <Link
              href="/plus"
              role="menuitem"
              className={styles.menuItem}
              onClick={() => setOpen(false)}
            >
              fbx Plus
            </Link>
          )}
          {user && (
            <Link
              href="/sell"
              role="menuitem"
              className={styles.menuItem}
              onClick={() => setOpen(false)}
            >
              {t("sell")}
            </Link>
          )}
          {user && (
            <Link
              href="/account"
              role="menuitem"
              className={styles.menuItem}
              onClick={() => setOpen(false)}
            >
              {t("account")}
            </Link>
          )}
          <CookieSettingsControl
            id="fbx-cookie-settings-menu"
            role="menuitem"
            className={styles.menuItem}
            onOpen={() => setOpen(false)}
          />
          {user && (
            <button
              type="button"
              role="menuitem"
              className={styles.menuItem}
              onClick={() => void logout().finally(() => router.replace("/login"))}
            >
              {t("signOut")}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
