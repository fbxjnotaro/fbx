"use client";

import { useTranslations } from "next-intl";
import styles from "./admin.module.css";

export function AdminCrm() {
  const t = useTranslations("admin.crm");
  return (
    <main>
      <h1 className={styles.pageTitle}>{t("title")}</h1>
      <p className={styles.intro}>{t("intro")}</p>
      <p className={styles.state}>{t("empty")}</p>
    </main>
  );
}
