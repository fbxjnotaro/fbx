import { Suspense, type ReactNode } from "react";
import { AppNavigation } from "@/components/map-home/AppNavigation";
import styles from "./plus.module.css";

export function PlusPageShell({ title, children }: { title: string; children: ReactNode }) {
  return (
    <>
      <AppNavigation />
      <main className={styles.page}>
        <h1 className={styles.title}>{title}</h1>
        <Suspense>{children}</Suspense>
      </main>
    </>
  );
}
