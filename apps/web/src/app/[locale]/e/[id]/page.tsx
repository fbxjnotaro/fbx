import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { headers } from "next/headers";
import { notFound } from "next/navigation";
import { cache } from "react";
import { AboutPageShell } from "@/components/about/AboutPageShell";
import { EventDetails } from "@/components/event-page/EventDetails";
import { EventPageHeader } from "@/components/event-page/EventPageHeader";
import { EventPhotos } from "@/components/event-page/EventPhotos";
import { HiddenPhotos } from "@/components/event-page/HiddenPhotos";
import { ReportEvent } from "@/components/event-page/ReportEvent";
import { ShareEvent } from "@/components/event-page/ShareEvent";
import { SignupInvite } from "@/components/event-page/SignupInvite";
import styles from "@/components/event-page/event-page.module.css";
import { resolveLocale } from "@/i18n/routing";
import { appUrl } from "@/lib/app-url";
import { eventPath } from "@/lib/event-page/api";
import { loadEventPage } from "@/lib/event-page/load";
import { formatDateRange } from "@/lib/map-home/format";

type Props = { params: Promise<{ locale: string; id: string }> };

const load = cache(async (id: string) => loadEventPage(id, (await headers()).get("cookie")));

/** WhatsApp and the like ask without a language, so the preview uses the one of the event. */
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const page = await load(id);
  if (!page) {
    const t = await getTranslations("eventPage.missing");
    return { title: `${t("title")} · Functional Box`, robots: { index: false } };
  }
  const { event } = page;
  const description = [formatDateRange(event, resolveLocale(page.sourceLocale)), event.venue]
    .filter(Boolean)
    .join(" · ");
  const url = new URL(eventPath(id), appUrl).href;
  const image = {
    url: new URL(`/api/event-image/${id}`, appUrl).href,
    width: 1200,
    height: 630,
    alt: event.title,
  };
  return {
    title: `${event.title} · Functional Box`,
    description,
    alternates: { canonical: url },
    openGraph: {
      type: "website",
      siteName: "Functional Box",
      title: event.title,
      description,
      url,
      images: [image],
    },
    twitter: { card: "summary_large_image", title: event.title, description, images: [image] },
  };
}

export default async function EventPage({ params }: Props) {
  const { id } = await params;
  const page = await load(id);
  if (!page) {
    notFound();
  }
  return (
    <AboutPageShell header={<EventPageHeader />}>
      <div className={styles.card}>
        <EventDetails
          event={page.event}
          titleId="event-title"
          heading="h1"
          pricesHref="/pricing"
          ended={page.ended}
        >
          <HiddenPhotos media={page.hiddenMedia} />
          <EventPhotos media={page.media} />
          <ShareEvent pageId={id} title={page.event.title} />
          <ReportEvent pageId={id} />
        </EventDetails>
      </div>
      <SignupInvite />
    </AboutPageShell>
  );
}
