"use client";

import { useLocale } from "next-intl";
import type { ReactNode } from "react";

/** Remount children when locale changes so client forms pick up new messages. */
export function LocaleKeyedChildren({ children }: { children: ReactNode }) {
  const locale = useLocale();
  return (
    <div key={locale} className="w-full max-w-md">
      {children}
    </div>
  );
}
