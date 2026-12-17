import type { ReactNode } from "react";
import { RequireAuth } from "@/components/RequireAuth";
import styles from "@/components/map-home/map-home.module.css";

export default function AuthenticatedLayout({ children }: { children: ReactNode }) {
  return (
    <div className={styles.root}>
      <RequireAuth>{children}</RequireAuth>
    </div>
  );
}
