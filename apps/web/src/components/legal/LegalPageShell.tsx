import { Link } from "@/i18n/navigation";
import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { AnimatedBackground } from "@/components/AnimatedBackground";
import { CookieSettingsControl } from "@/components/CookieSettingsControl";
import { SiteHeader } from "@/components/SiteHeader";
import { LegalBody } from "@/components/legal/LegalDocument";
import type { LegalDocumentContent } from "@/content/legal-types";

export async function LegalPageShell({
  document,
  children,
}: {
  document: LegalDocumentContent;
  children?: ReactNode;
}) {
  const t = await getTranslations("legal");
  const tFooter = await getTranslations("footer");
  const year = new Date().getFullYear();

  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 mx-auto w-full max-w-3xl flex-1 px-6 py-12 md:px-12">
        <Link href="/" className="text-sm text-fbx-primary hover:underline">
          {t("backHome")}
        </Link>
        <article className="mt-8">
          <h1 className="text-3xl font-bold text-white">{document.title}</h1>
          <LegalBody blocks={document.blocks} />
          {children}
        </article>
      </main>
      <footer className="relative z-10 border-t border-white/10 px-6 py-6 text-center text-sm text-white/60 md:px-12">
        <Link href="/privacy" className="hover:text-white">
          {tFooter("privacy")}
        </Link>
        {" · "}
        <Link href="/cookies" className="hover:text-white">
          {tFooter("cookies")}
        </Link>
        {" · "}
        <CookieSettingsControl />
        {" · "}
        <Link href="/terms" className="hover:text-white">
          {tFooter("terms")}
        </Link>
        <p className="mt-2">{t("copyright", { year })}</p>
      </footer>
    </div>
  );
}
