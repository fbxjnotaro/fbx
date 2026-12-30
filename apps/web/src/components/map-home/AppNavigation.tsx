"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { useEffect, useId, useRef, useState } from "react";
import { Icon, type IconName } from "@/components/Icon";
import { CookieSettingsControl } from "@/components/CookieSettingsControl";
import { useSessionUser } from "@/components/RequireAuth";
import { useSignOut } from "@/hooks/use-sign-out";
import { Link, usePathname } from "@/i18n/navigation";
import { useOffersPlus } from "@/lib/plus/use-offers-plus";
import { usePlusEnabled } from "@/lib/plus/use-plus-enabled";
import type { SessionUser } from "@/lib/auth-api";
import styles from "./map-home.module.css";

const NAV_ITEMS = [
  { href: "/explore", labelKey: "nav.explore" },
  { href: "/events", labelKey: "nav.events" },
  { href: "/dashboard", labelKey: "nav.dashboard" },
] as const;

const TABS: readonly {
  href: string;
  labelKey: "nav.explore" | "nav.myEvents" | "nav.account";
  icon: IconName;
  /** Pages below the tab that do not share its address. */
  holds: readonly string[];
}[] = [
  { href: "/explore", labelKey: "nav.explore", icon: "map", holds: ["/orders", "/dashboard"] },
  { href: "/events", labelKey: "nav.myEvents", icon: "calendar", holds: [] },
  { href: "/profile", labelKey: "nav.account", icon: "account", holds: ["/account", "/plus", "/sell"] },
];

const isUnder = (pathname: string, href: string) =>
  pathname === href || pathname.startsWith(`${href}/`);

/** One task at a time: these pages have their own button at the bottom. */
const isTask = (pathname: string) =>
  isUnder(pathname, "/tickets") || pathname === "/events/new" || /^\/events\/[^/]+\/edit$/.test(pathname);

const isCurrent = (pathname: string, href: string) =>
  pathname === href || pathname.startsWith(`${href}/`) ? "page" : undefined;

export function initialsOf(user: SessionUser | null): string {
  const source = user?.display_name?.trim() || user?.email?.split("@")[0] || "";
  const parts = source.split(/[\s._-]+/).filter(Boolean);
  const initials = parts
    .slice(0, 2)
    .map((part) => part[0]!.toUpperCase())
    .join("");
  return initials || "·";
}

export function AppNavigation({ onOpenSettings }: { onOpenSettings?: () => void }) {
  const pathname = usePathname();
  const offersPlus = useOffersPlus(useSessionUser() !== null, pathname);

  return (
    <>
      <DesktopHeader offersPlus={offersPlus} onOpenSettings={onOpenSettings} />
      <TouchNavigation pathname={pathname} />
    </>
  );
}

/** Phones and tablets: tabs at the bottom or at the side, and the way back on the pages below them. */
function TouchNavigation({ pathname }: { pathname: string }) {
  const t = useTranslations("appShell");
  const current = TABS.find((tab) =>
    [tab.href, ...tab.holds].some((href) => isUnder(pathname, href)),
  );
  const parent = current ?? TABS[0]!;
  const isTop = pathname === parent.href;
  return (
    <>
      {!isTop && (
        <div className={styles.touchBar}>
          <Link href={parent.href} className={styles.touchBack}>
            <Icon name="back" />
            {t(parent.labelKey)}
          </Link>
        </div>
      )}
      {!isTask(pathname) && (
        <nav className={styles.tabs} aria-label={t("nav.label")}>
          <Image
            src="/favicon-on-light.svg"
            alt=""
            width={38}
            height={38}
            className={styles.tabsLogo}
            unoptimized
          />
          {TABS.map((tab) => (
            <Link
              key={tab.href}
              href={tab.href}
              className={styles.tab}
              aria-current={tab === current ? (isTop ? "page" : "true") : undefined}
            >
              <span className={styles.tabIcon}>
                <Icon name={tab.icon} />
              </span>
              {t(tab.labelKey)}
            </Link>
          ))}
        </nav>
      )}
    </>
  );
}

function DesktopHeader({
  offersPlus,
  onOpenSettings,
}: {
  offersPlus: boolean;
  onOpenSettings?: () => void;
}) {
  const t = useTranslations("appShell");
  const tHeader = useTranslations("header");
  const tCommon = useTranslations("common");
  const pathname = usePathname();
  const user = useSessionUser();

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
            aria-current={isCurrent(pathname, item.href)}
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
        {!user && (
          <Link href="/login" className={styles.loginLink}>
            {tCommon("logIn")}
          </Link>
        )}
        <ProfileMenu onOpenSettings={onOpenSettings} />
      </div>
    </header>
  );
}

function ProfileMenu({ onOpenSettings }: { onOpenSettings?: () => void }) {
  const t = useTranslations("appShell.profile");
  const tShell = useTranslations("appShell");
  const tCommon = useTranslations("common");
  const user = useSessionUser();
  const plusEnabled = usePlusEnabled();
  const { signOut, status: signOutStatus } = useSignOut();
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
        aria-label={tShell("menu")}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((value) => !value)}
      >
        {user ? (
          <span className={styles.avatarInitials}>{initialsOf(user)}</span>
        ) : (
          <span>
            <span aria-hidden="true">☰</span> {tShell("menu")}
          </span>
        )}
      </button>
      {open && (
        <div id={menuId} role="menu" className={styles.menu}>
          {user && <div className={styles.menuEmail}>{user.email}</div>}
          {!user && (
            <>
              <Link href="/login" role="menuitem" className={styles.menuItem}>
                {tCommon("logIn")}
              </Link>
              <Link href="/signup" role="menuitem" className={styles.menuItem}>
                {tCommon("signUp")}
              </Link>
            </>
          )}
          {user && onOpenSettings && (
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
              disabled={signOutStatus === "working"}
              onClick={() => void signOut()}
            >
              {t("signOut")}
            </button>
          )}
          {signOutStatus === "failed" && (
            <p role="alert" className={styles.menuError}>
              {tShell("signOutFailed")}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
