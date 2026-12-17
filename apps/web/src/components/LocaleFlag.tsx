import type { ComponentType } from "react";
import DE from "country-flag-icons/react/3x2/DE";
import ES from "country-flag-icons/react/3x2/ES";
import FR from "country-flag-icons/react/3x2/FR";
import IT from "country-flag-icons/react/3x2/IT";
import US from "country-flag-icons/react/3x2/US";
import type { AppLocale } from "@/i18n/routing";

// country-flag-icons uses HTMLSVGElement in its prop types
type FlagIcon = ComponentType<{ className?: string; title?: string }>;

export const LOCALE_FLAG_ICONS: Record<AppLocale, FlagIcon> = {
  en: US,
  de: DE,
  fr: FR,
  it: IT,
  es: ES,
};

export function localeCodeLabel(locale: AppLocale): string {
  return locale.toUpperCase();
}

interface LocaleFlagProps {
  locale: AppLocale;
  className?: string;
  title?: string;
}

export function LocaleFlag({ locale, className, title }: LocaleFlagProps) {
  const Flag = LOCALE_FLAG_ICONS[locale];
  return (
    <Flag
      className={className}
      aria-hidden={title ? undefined : true}
      title={title}
    />
  );
}
