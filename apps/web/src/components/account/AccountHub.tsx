"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { CookieSettingsControl } from "@/components/CookieSettingsControl";
import { Icon, type IconName } from "@/components/Icon";
import { initialsOf } from "@/components/map-home/AppNavigation";
import { DiscoverySettings } from "@/components/map-home/DiscoverySettings";
import { useSessionUser } from "@/components/RequireAuth";
import { useSignOut } from "@/hooks/use-sign-out";
import { Link } from "@/i18n/navigation";
import type { SessionUser } from "@/lib/auth-api";
import { useProfile } from "@/lib/map-home/use-profile";
import { fetchMyPlus, type MyPlus } from "@/lib/plus/plus-api";
import { usePlusEnabled } from "@/lib/plus/use-plus-enabled";
import styles from "./hub.module.css";

/** The account tab on phones and tablets: everything the profile menu holds on a computer. */
export function AccountHub() {
  const t = useTranslations();
  const user = useSessionUser();

  return (
    <main className={styles.page}>
      <h1 className="sr-only">{t("appShell.nav.account")}</h1>
      {user ? (
        <SignedIn user={user} />
      ) : (
        <div className={styles.enter}>
          <Link href="/login" className={`${styles.button} ${styles.primary}`}>
            {t("common.logIn")}
          </Link>
          <Link href="/signup" className={styles.button}>
            {t("common.signUp")}
          </Link>
        </div>
      )}
      <div className={styles.group}>
        <CookieSettingsRow />
        <Row href="/privacy" icon="shield" label={t("footer.privacy")} />
        <Row href="/terms" icon="document" label={t("footer.terms")} />
        <Row href="/about" icon="info" label={t("footer.about")} />
      </div>
      {user && <SignOut />}
    </main>
  );
}

function Row({
  href,
  icon,
  label,
  value,
}: {
  href: string;
  icon: IconName;
  label: string;
  value?: string;
}) {
  return (
    <Link href={href} className={styles.row}>
      <Icon name={icon} />
      <span className={styles.label}>{label}</span>
      {value && <span className={styles.value}>{value}</span>}
      <Icon name="next" size={18} />
    </Link>
  );
}

function CookieSettingsRow() {
  return (
    <div className={styles.cookies}>
      <Icon name="cookie" />
      <CookieSettingsControl className={styles.row} />
      <Icon name="next" size={18} />
    </div>
  );
}

function SignedIn({ user }: { user: SessionUser }) {
  const t = useTranslations();
  const profile = useProfile(true);
  const plusEnabled = usePlusEnabled();
  const [plus, setPlus] = useState<MyPlus | null>(null);
  const [settings, setSettings] = useState(false);

  useEffect(() => {
    let live = true;
    fetchMyPlus().then(
      (mine) => live && setPlus(mine),
      () => {},
    );
    return () => {
      live = false;
    };
  }, []);

  return (
    <>
      <div className={styles.who}>
        <span className={styles.avatar} aria-hidden="true">
          {initialsOf(user)}
        </span>
        <div className={styles.names}>
          {user.display_name && <b>{user.display_name}</b>}
          <span>{user.email}</span>
        </div>
      </div>
      <div className={styles.group}>
        {plusEnabled && (
          <Row
            href="/plus"
            icon="plus"
            label="fbx Plus"
            value={plus?.active ? t("appShell.profile.plusActive") : undefined}
          />
        )}
        {plusEnabled && plus && plus.interval === null && !plus.sees_offers && (
          <Row href="/pricing" icon="price" label={t("header.pricing")} />
        )}
        <button type="button" className={styles.row} onClick={() => setSettings(true)}>
          <Icon name="heart" />
          <span className={styles.label}>{t("mapHome.settings.interests")}</span>
          <Icon name="next" size={18} />
        </button>
        <Row href="/sell" icon="store" label={t("appShell.profile.sell")} />
        <Row href="/account" icon="user" label={t("appShell.profile.account")} />
      </div>
      <DiscoverySettings
        open={settings}
        onClose={() => setSettings(false)}
        interestTags={profile.state.status === "ready" ? profile.state.profile.interests : null}
        seesOffers={plus?.sees_offers === true}
        saveFailed={profile.interestsFailed}
        onChange={(next) => void profile.saveInterests(next)}
      />
    </>
  );
}

function SignOut() {
  const t = useTranslations("appShell");
  const { signOut, status } = useSignOut();
  return (
    <div className={styles.group}>
      <button
        type="button"
        className={`${styles.row} ${styles.signOut}`}
        disabled={status === "working"}
        onClick={() => void signOut()}
      >
        <Icon name="signOut" />
        <span className={styles.label}>{t("profile.signOut")}</span>
      </button>
      {status === "failed" && (
        <p role="alert" className={styles.problem}>
          {t("signOutFailed")}
        </p>
      )}
    </div>
  );
}
