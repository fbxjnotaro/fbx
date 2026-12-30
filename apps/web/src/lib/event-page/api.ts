import { coreRequest } from "@/lib/core-api";
import type { MediaPlatform } from "@/lib/events/organizer-api";
import { parseCoreEvent } from "@/lib/map-home/events-api";
import type { DiscoveryEvent } from "@/lib/map-home/types";

export const REPORT_REASONS = ["sexual", "sexist", "wrong", "other"] as const;
export type ReportReason = (typeof REPORT_REASONS)[number];

export type PublicMedia = { platform: MediaPlatform; url: string; embed_url: string };

export type EventPage = {
  event: DiscoveryEvent;
  sourceLocale: string;
  ended: boolean;
  media: PublicMedia[];
};

export const PLATFORM_NAMES: Record<MediaPlatform, string> = {
  instagram: "Instagram",
  facebook: "Facebook",
  youtube: "YouTube",
};

export function eventPath(pageId: string): string {
  return `/e/${pageId}`;
}

export function parseEventPage(raw: unknown): EventPage {
  const event = parseCoreEvent(raw);
  if (!event) {
    throw new Error("Core returned an unexpected event page");
  }
  const body = raw as { source_locale: string; ended: boolean; media: PublicMedia[] };
  return { event, sourceLocale: body.source_locale, ended: body.ended, media: body.media };
}

export async function getEventPage(pageId: string): Promise<EventPage> {
  return parseEventPage(await coreRequest(`/v1/events/${encodeURIComponent(pageId)}/page`));
}

export function reportEvent(pageId: string, reason: ReportReason, message: string): Promise<void> {
  return coreRequest(`/v1/events/${encodeURIComponent(pageId)}/report`, {
    method: "POST",
    json: { reason, message },
  });
}
