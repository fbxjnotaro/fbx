"use client";

import { useCallback } from "react";
import plusStyles from "@/components/plus/plus.module.css";
import { useRouter } from "@/i18n/navigation";
import { useSeller } from "./SellerArea";
import { SellerEmbed } from "./SellerEmbed";

export function SellerOnboarding() {
  const router = useRouter();
  const { reload } = useSeller();
  const onExit = useCallback(() => {
    reload();
    router.push("/sell/status");
  }, [reload, router]);

  return (
    <section className={plusStyles.panel}>
      <SellerEmbed component="account-onboarding" onExit={onExit} />
    </section>
  );
}
