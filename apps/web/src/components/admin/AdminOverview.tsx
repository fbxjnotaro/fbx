"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Link } from "@/i18n/navigation";
import { listAdminEvents, listAdminTeam, listAdminUsers } from "@/lib/admin-api";
import styles from "./admin.module.css";

export function AdminOverview() {
  const t = useTranslations("admin.overview");
  const [counts, setCounts] = useState<{ events: number; users: number; team: number } | null>(
    null,
  );

  useEffect(() => {
    Promise.all([listAdminEvents(), listAdminUsers(), listAdminTeam()])
      .then(([events, users, team]) =>
        setCounts({ events: events.length, users: users.length, team: team.length }),
      )
      .catch(() => setCounts({ events: 0, users: 0, team: 0 }));
  }, []);

  return (
    <main>
      <h1 className={styles.pageTitle}>{t("title")}</h1>
      <p className={styles.intro}>{t("intro")}</p>
      <div className={styles.cards}>
        <article className={styles.card}>
          <h2>{t("events")}</h2>
          <p>{counts ? t("eventsCount", { count: counts.events }) : t("loading")}</p>
          <Link href="/adminx7ua/events">{t("open")}</Link>
        </article>
        <article className={styles.card}>
          <h2>{t("team")}</h2>
          <p>{counts ? t("teamCount", { count: counts.team }) : t("loading")}</p>
          <Link href="/adminx7ua/team">{t("open")}</Link>
        </article>
        <article className={styles.card}>
          <h2>{t("konten")}</h2>
          <p>{counts ? t("kontenCount", { count: counts.users }) : t("loading")}</p>
          <Link href="/adminx7ua/konten">{t("open")}</Link>
        </article>
      </div>
    </main>
  );
}
