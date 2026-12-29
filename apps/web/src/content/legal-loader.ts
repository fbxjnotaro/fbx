import { resolveLocale, type AppLocale } from "@/i18n/routing";
import type { LegalDocumentContent } from "./legal-types";
import { cookiesDe } from "./cookies/de";
import { cookiesEn } from "./cookies/en";
import { cookiesEs } from "./cookies/es";
import { cookiesFr } from "./cookies/fr";
import { cookiesIt } from "./cookies/it";
import { privacyDe } from "./privacy/de";
import { privacyEn } from "./privacy/en";
import { privacyEs } from "./privacy/es";
import { privacyFr } from "./privacy/fr";
import { privacyIt } from "./privacy/it";
import { termsDe } from "./terms/de";
import { termsEn } from "./terms/en";
import { termsEs } from "./terms/es";
import { termsFr } from "./terms/fr";
import { termsIt } from "./terms/it";

export type LegalSlug = "terms" | "privacy" | "cookies";

const DOCUMENTS: Record<LegalSlug, Record<AppLocale, LegalDocumentContent>> = {
  terms: { de: termsDe, en: termsEn, es: termsEs, fr: termsFr, it: termsIt },
  privacy: { de: privacyDe, en: privacyEn, es: privacyEs, fr: privacyFr, it: privacyIt },
  cookies: { de: cookiesDe, en: cookiesEn, es: cookiesEs, fr: cookiesFr, it: cookiesIt },
};

export function getLegalDocument(slug: LegalSlug, locale?: string): LegalDocumentContent {
  return DOCUMENTS[slug][resolveLocale(locale)];
}
