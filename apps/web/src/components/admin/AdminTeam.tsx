"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { listAdminTeam, type AdminAccount } from "@/lib/admin-api";
import styles from "./admin.module.css";

export function AdminTeam() {
  const t = useTranslations("admin.team");
  const [rows, setRows] = useState<AdminAccount[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    listAdminTeam()
      .then(setRows)
      .catch(() => setError(true));
  }, []);

  return (
    <main>
      <h1 className={styles.pageTitle}>{t("title")}</h1>
      <p className={styles.intro}>{t("intro")}</p>
      {error && <p className={styles.banner}>{t("loadError")}</p>}
      {rows === null && !error && <p className={styles.state}>{t("loading")}</p>}
      {rows && (
        <div className={styles.tableWrap} style={{ marginTop: 24 }}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>{t("email")}</th>
                <th>{t("name")}</th>
                <th>{t("role")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td>{row.email}</td>
                  <td>{row.display_name ?? "—"}</td>
                  <td>{t("roleAdmin")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
