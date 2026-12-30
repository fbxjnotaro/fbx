import { useTranslations } from "next-intl";
import { AboutPageShell } from "@/components/about/AboutPageShell";
import { EventPageHeader } from "@/components/event-page/EventPageHeader";
import { Link } from "@/i18n/navigation";

export default function EventNotFound() {
  const t = useTranslations("eventPage.missing");
  return (
    <AboutPageShell header={<EventPageHeader />}>
      <div className="mx-auto max-w-xl text-center text-white">
        <h1 className="text-3xl font-semibold">{t("title")}</h1>
        <p className="mt-4 text-white/80">{t("text")}</p>
        <Link href="/" className="mt-8 inline-block underline underline-offset-4">
          {t("home")}
        </Link>
      </div>
    </AboutPageShell>
  );
}
