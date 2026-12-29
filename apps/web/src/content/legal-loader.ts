import { resolveLocale, type AppLocale } from "@/i18n/routing";
import type { LegalDocumentContent } from "./legal-types";
import { cookiesDocument } from "./cookies-content";
import { privacyDocument } from "./privacy-content";
import { termsDe } from "./terms/de";
import { termsEn } from "./terms/en";
import { termsEs } from "./terms/es";
import { termsFr } from "./terms/fr";
import { termsIt } from "./terms/it";

export type LegalSlug = "terms" | "privacy" | "cookies";

const TERMS: Record<AppLocale, LegalDocumentContent> = {
  en: termsEn,
  de: termsDe,
  fr: termsFr,
  it: termsIt,
  es: termsEs,
};

/** The terms exist in every language. Privacy and cookies are still English only. */
export function getLegalDocument(slug: LegalSlug, locale?: string): LegalDocumentContent {
  switch (slug) {
    case "terms":
      return TERMS[resolveLocale(locale)];
    case "privacy":
      return privacyDocument;
    case "cookies":
      return cookiesDocument;
  }
}
