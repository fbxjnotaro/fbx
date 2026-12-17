import { defineRouting } from "next-intl/routing";

export const LOCALE_COOKIE = "NEXT_LOCALE";

export const locales = ["en", "de", "fr", "it", "es"] as const;
export type AppLocale = (typeof locales)[number];

export const defaultLocale: AppLocale = "en";

export const routing = defineRouting({
  locales: [...locales],
  defaultLocale,
  localePrefix: "never",
  localeCookie: {
    name: LOCALE_COOKIE,
    maxAge: 60 * 60 * 24 * 365,
  },
});

export const LOCALE_OPTIONS: {
  code: AppLocale;
  label: string;
  country: "US" | "DE" | "FR" | "IT" | "ES";
}[] = [
  { code: "en", label: "English", country: "US" },
  { code: "de", label: "Deutsch", country: "DE" },
  { code: "fr", label: "Français", country: "FR" },
  { code: "it", label: "Italiano", country: "IT" },
  { code: "es", label: "Español", country: "ES" },
];

const regionalFallback: Record<string, AppLocale> = {
  "de-ch": "de",
  "de-de": "de",
  "fr-ch": "fr",
  "fr-fr": "fr",
  "it-it": "it",
  "it-ch": "it",
  "es-es": "es",
};

export function resolveLocale(requested: string | null | undefined): AppLocale {
  if (!requested) {
    return defaultLocale;
  }

  const normalized = requested.trim().toLowerCase().replace("_", "-");
  if (locales.includes(normalized as AppLocale)) {
    return normalized as AppLocale;
  }

  const base = normalized.split("-")[0];
  if (locales.includes(base as AppLocale)) {
    return base as AppLocale;
  }

  if (regionalFallback[normalized]) {
    return regionalFallback[normalized];
  }

  return defaultLocale;
}
