import { getTranslations, setRequestLocale } from "next-intl/server";
import { AnimatedBackground } from "@/components/AnimatedBackground";
import { ModelLadder } from "@/components/ModelLadder";
import { HomeReachRings } from "@/components/home/HomeReachRings";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { Link } from "@/i18n/navigation";

export default async function HomePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations();

  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 mx-auto w-full max-w-6xl flex-1 px-6 pb-20 md:px-12">
        <section className="relative flex min-h-[calc(100svh-5.5rem)] max-w-3xl flex-col justify-center py-16">
          <HomeReachRings />
          <h1>
            <span className="block text-[clamp(4.5rem,14vw,9rem)] font-black leading-none text-fbx-sand">
              {t("common.brand")}
            </span>
            <span className="mt-4 block text-3xl font-bold leading-tight text-white md:text-5xl">
              {t("home.hero.title")}
            </span>
          </h1>
          <p className="mt-6 max-w-[60ch] text-lg text-white/80 md:text-xl">
            {t("home.hero.subtitle")}
          </p>
          <div className="mt-10 flex flex-wrap items-center gap-x-8 gap-y-4">
            <Link
              href="/signup"
              className="rounded-full bg-fbx-primary px-6 py-3 font-semibold text-fbx-ink shadow-lg hover:bg-fbx-primary/90"
            >
              {t("home.getStarted")}
            </Link>
            <a
              href="#model"
              className="inline-flex items-center gap-1.5 font-semibold text-white/85 underline-offset-4 hover:text-white hover:underline"
            >
              {t("home.hero.howItWorks")}
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
                className="size-5"
                aria-hidden
              >
                <path
                  fillRule="evenodd"
                  d="M5.23 7.21a.75.75 0 011.06.02L10 10.94l3.71-3.71a.75.75 0 111.06 1.06l-4.24 4.25a.75.75 0 01-1.06 0L5.21 8.29a.75.75 0 01.02-1.08z"
                  clipRule="evenodd"
                />
              </svg>
            </a>
          </div>
        </section>
        <ModelLadder />
      </main>
      <SiteFooter />
    </div>
  );
}
