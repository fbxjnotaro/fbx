import type { Metadata } from "next";
import { hasLocale, NextIntlClientProvider } from "next-intl";
import {
  getMessages,
  getTranslations,
  setRequestLocale,
} from "next-intl/server";
import { notFound } from "next/navigation";
// From npm, not next/font/google: that one downloads from Google in every build and fails with it.
import "@fontsource-variable/roboto";
import { CookieConsentBar } from "@/components/CookieConsentBar";
import { routing, type AppLocale } from "@/i18n/routing";

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({
    locale: locale as AppLocale,
    namespace: "metadata",
  });
  return {
    title: t("title"),
    description: t("description"),
    icons: {
      icon: [
        { url: "/favicon-on-light.svg", type: "image/svg+xml", media: "(prefers-color-scheme: light)" },
        { url: "/favicon-on-dark.svg", type: "image/svg+xml", media: "(prefers-color-scheme: dark)" },
        { url: "/favicon.png", type: "image/png", sizes: "32x32" },
      ],
      shortcut: "/favicon.png",
    },
  };
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    notFound();
  }

  setRequestLocale(locale);
  const messages = await getMessages();

  return (
    <html
      lang={locale}
      className="h-full"
      suppressHydrationWarning
    >
      <body className="min-h-full antialiased" suppressHydrationWarning>
        <NextIntlClientProvider messages={messages}>
          {children}
          <CookieConsentBar />
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
