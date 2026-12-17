import type { LegalDocumentContent } from "./legal-types";
import { cookiesDocument } from "./cookies-content";
import { privacyDocument } from "./privacy-content";
import { termsDocument } from "./terms-content";

export type LegalSlug = "terms" | "privacy" | "cookies";

const ENGLISH: Record<LegalSlug, LegalDocumentContent> = {
  terms: termsDocument,
  privacy: privacyDocument,
  cookies: cookiesDocument,
};

/** Phase 1: always English. Phase 2: locale-specific files or Core CMS. */
export function getLegalDocument(
  slug: LegalSlug,
  _locale?: string,
): LegalDocumentContent {
  return ENGLISH[slug];
}
