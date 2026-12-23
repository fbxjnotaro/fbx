"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { listAdminBusinesses, type AdminBusiness } from "@/lib/admin-api";
import styles from "./admin.module.css";

export function AdminBusinesses() {
  const t = useTranslations("admin.produkte");
  const [rows, setRows] = useState<AdminBusiness[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    listAdminBusinesses()
      .then(setRows)
      .catch(() => setError(true));
  }, []);

  return (
    <main>
      <h1 className={styles.pageTitle}>{t("title")}</h1>
      <p className={styles.intro}>{t("intro")}</p>
      {error && <p className={styles.banner}>{t("loadError")}</p>}
      {rows === null && !error && <p className={styles.state}>{t("loading")}</p>}
      {rows && rows.length === 0 && <p className={styles.state}>{t("empty")}</p>}
      {rows && rows.length > 0 && (
        <div className={styles.tableWrap} style={{ marginTop: 24 }}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>{t("name")}</th>
                <th>{t("email")}</th>
                <th>{t("owner")}</th>
                <th>{t("verified")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td>{row.title}</td>
                  <td>{row.email}</td>
                  <td>{row.owner_email ?? row.owner_id}</td>
                  <td>{row.is_verified ? t("yes") : t("no")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
