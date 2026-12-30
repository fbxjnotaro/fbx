"use client";

import { useTranslations } from "next-intl";
import { useAuthState } from "@/hooks/use-auth-state";
import { Link } from "@/i18n/navigation";

export function SignupInvite() {
  const t = useTranslations("eventPage.invite");
  if (useAuthState().status !== "signedOut") {
    return null;
  }
  return (
    <p className="mt-6 text-center text-sm text-white/75">
      {t("text")}{" "}
      <Link href="/signup" className="font-medium text-white underline underline-offset-4">
        {t("action")}
      </Link>
    </p>
  );
}
