"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { Icon, type IconName } from "@/components/Icon";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import { Link, usePathname } from "@/i18n/navigation";
import type { SessionUser } from "@/lib/auth-api";
import styles from "./map-home.module.css";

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

/** One task at a time on a touch screen: these pages have their own button at the bottom. */
const isTask = (pathname: string) =>
  isUnder(pathname, "/tickets") || pathname === "/events/new" || /^\/events\/[^/]+\/edit$/.test(pathname);

export function initialsOf(user: SessionUser | null): string {
  const source = user?.display_name?.trim() || user?.email?.split("@")[0] || "";
  const parts = source.split(/[\s._-]+/).filter(Boolean);
  const initials = parts
    .slice(0, 2)
    .map((part) => part[0]!.toUpperCase())
    .join("");
  return initials || "·";
}

/**
 * The three places of the app: at the bottom on a phone, at the side on wider screens. Phones and
 * tablets also get the way back on the pages below them.
 */
export function AppNavigation() {
  const pathname = usePathname();
  const touch = useTouchLayout();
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
      {!(touch && isTask(pathname)) && (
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
