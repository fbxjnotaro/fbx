import { getLocale } from "next-intl/server";
import { LegalCrossLinks } from "@/components/legal/LegalDocument";
import { LegalPageShell } from "@/components/legal/LegalPageShell";
import { getLegalDocument } from "@/content/legal-loader";

export default async function CookiesPage() {
  const locale = await getLocale();
  const document = getLegalDocument("cookies", locale);

  return (
    <LegalPageShell document={document}>
      <LegalCrossLinks />
    </LegalPageShell>
  );
}
