"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { listAdminUsers, type AdminAccount } from "@/lib/admin-api";
import styles from "./admin.module.css";

export function AdminAccounts() {
  const t = useTranslations("admin.konten");
  const [query, setQuery] = useState("");
  const [rows, setRows] = useState<AdminAccount[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    setError(false);
    listAdminUsers(query.trim() || undefined)
      .then(setRows)
      .catch(() => setError(true));
  }, [query]);

  return (
    <main>
      <h1 className={styles.pageTitle}>{t("title")}</h1>
      <p className={styles.intro}>{t("intro")}</p>
      <label className={styles.field} style={{ marginTop: 24, maxWidth: 360 }}>
        <span>{t("search")}</span>
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={t("searchPlaceholder")}
        />
      </label>
      {error && <p className={styles.banner}>{t("loadError")}</p>}
      {rows === null && !error && <p className={styles.state}>{t("loading")}</p>}
      {rows && rows.length === 0 && <p className={styles.state}>{t("empty")}</p>}
      {rows && rows.length > 0 && (
        <div className={styles.tableWrap} style={{ marginTop: 24 }}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>{t("email")}</th>
                <th>{t("name")}</th>
                <th>{t("role")}</th>
                <th>{t("status")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td>{row.email}</td>
                  <td>{row.display_name ?? "—"}</td>
                  <td>{row.role}</td>
                  <td>
                    {row.status}
                    <div className={styles.muted}>
                      {row.email_verified ? t("verified") : t("unverified")}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
