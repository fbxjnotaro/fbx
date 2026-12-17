"use client";

import { turnstileEnabled } from "@/lib/turnstile-config";
import {
  isHoneypotTriggered,
  markSubmitAttempt,
  verifyTurnstileWithApi,
} from "@/lib/public-form-guard";
import { useTranslations } from "next-intl";
import { useCallback, useState } from "react";

export function usePublicFormGuard() {
  const t = useTranslations("auth");
  const [honeypot, setHoneypot] = useState("");
  const [turnstileToken, setTurnstileToken] = useState<string | null>(null);

  const guardBeforeSubmit = useCallback(async (): Promise<string | null> => {
    if (!markSubmitAttempt()) {
      return t("errors.submitTooFast");
    }
    if (isHoneypotTriggered(honeypot)) {
      return t("errors.botBlocked");
    }
    if (turnstileEnabled && turnstileToken !== "disabled") {
      const ok = await verifyTurnstileWithApi(turnstileToken);
      if (!ok) {
        return t("errors.botBlocked");
      }
    }
    return null;
  }, [honeypot, turnstileToken, t]);

  return {
    honeypot,
    setHoneypot,
    setTurnstileToken,
    guardBeforeSubmit,
  };
}
