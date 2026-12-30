import { coreRequest } from "@/lib/core-api";
import type { EventMedia, MediaPlatform } from "@/lib/events/organizer-api";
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
  /** What visitors do not see. Null for everyone but the owner. */
  hiddenMedia: EventMedia[] | null;
};

export const PLATFORM_NAMES: Record<MediaPlatform, string> = {
  instagram: "Instagram",
  facebook: "Facebook",
  youtube: "YouTube",
};

/**
 * Instagram adds 28 characters to the address of a post from a private account. Only a guess:
 * the account can have become public since.
 */
export function looksPrivate(url: string): boolean {
  return /instagram\.com\/(?:[\w.]+\/)?(?:p|reels?|tv)\/[\w-]{29,}/i.test(url);
}

export function eventPath(pageId: string): string {
  return `/e/${pageId}`;
}

export function parseEventPage(raw: unknown): EventPage {
  const event = parseCoreEvent(raw);
  if (!event) {
    throw new Error("Core returned an unexpected event page");
  }
  const body = raw as {
    source_locale: string;
    ended: boolean;
    media: PublicMedia[];
    hidden_media: EventMedia[] | null;
  };
  return {
    event,
    sourceLocale: body.source_locale,
    ended: body.ended,
    media: body.media,
    hiddenMedia: body.hidden_media,
  };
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
