import type { DiscoveryEvent, Price } from "./types";

export function formatDistance(km: number, locale: string): string {
  const value = new Intl.NumberFormat(locale, { maximumFractionDigits: km < 10 ? 1 : 0 }).format(km);
  return `${value} km`;
}

type EventTime = Pick<DiscoveryEvent, "startsAt" | "endsAt" | "timeZone" | "isAllDay">;

const ALL_DAY: Record<string, string> = {
  de: "Ganztägig",
  en: "All day",
  fr: "Toute la journée",
  it: "Tutto il giorno",
  es: "Todo el día",
};

/** An all-day event from midnight to midnight was given no hours. */
export function hasHours(startsAt: Date, endsAt: Date, timeZone: string): boolean {
  const time = new Intl.DateTimeFormat("en", {
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    timeZone,
  });
  return time.format(startsAt) !== "00:00" || !["00:00", "23:59"].includes(time.format(endsAt));
}

/** The hour it starts, or that it lasts all day. */
export function formatTime(event: EventTime, locale: string): string {
  return event.isAllDay
    ? (ALL_DAY[locale.slice(0, 2)] ?? ALL_DAY.en!)
    : new Intl.DateTimeFormat(locale, {
        hour: "2-digit",
        minute: "2-digit",
        timeZone: event.timeZone,
      }).format(event.startsAt);
}

/** The town of an address with a postcode, else the place as it was written. */
export function shortPlace(venue: string): string {
  return /(?:^|,)\s*(?:[A-Z]{1,2}-)?\d{4,5}\s+([^,]+)/.exec(venue)?.[1]?.trim() ?? venue;
}

export function formatWhen(event: EventTime, locale: string): string {
  const { startsAt, timeZone } = event;
  const day = new Intl.DateTimeFormat(locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone,
  });
  if (event.isAllDay) {
    return allDayText(event, day, locale);
  }
  const time = new Intl.DateTimeFormat(locale, {
    hour: "2-digit",
    minute: "2-digit",
    timeZone,
  }).format(startsAt);
  return `${day.format(startsAt)} · ${time}`;
}

/** "9 Jan · All day · 09:00 – 18:00". The hours hold for each of the days. */
function allDayText(event: EventTime, day: Intl.DateTimeFormat, locale: string): string {
  const { startsAt, endsAt, timeZone } = event;
  // An event that ends at midnight does not reach into the next day.
  const lastMoment = new Date(Math.max(startsAt.getTime(), endsAt.getTime() - 1));
  const days =
    day.format(startsAt) === day.format(lastMoment)
      ? day.format(startsAt)
      : day.formatRange(startsAt, lastMoment);
  const time = new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit", timeZone });
  const hours = hasHours(startsAt, endsAt, timeZone)
    ? `${time.format(startsAt)} – ${time.format(endsAt)}`
    : null;
  return [days, ALL_DAY[locale.slice(0, 2)] ?? ALL_DAY.en, hours].filter(Boolean).join(" · ");
}

export function formatDateRange(event: EventTime, locale: string): string {
  const { startsAt, endsAt, timeZone } = event;
  const day = new Intl.DateTimeFormat(locale, { dateStyle: "full", timeZone });
  if (event.isAllDay) {
    return allDayText(event, day, locale);
  }
  const lastMoment = new Date(Math.max(startsAt.getTime(), endsAt.getTime() - 1));
  if (day.format(startsAt) !== day.format(lastMoment)) {
    return new Intl.DateTimeFormat(locale, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone,
    }).formatRange(startsAt, endsAt);
  }
  const time = new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit", timeZone });
  return `${day.format(startsAt)} · ${time.format(startsAt)} – ${time.format(endsAt)}`;
}

export function formatPaidPrice(price: Extract<Price, { kind: "paid" }>, locale: string): string {
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency: price.currency,
    maximumFractionDigits: price.amount % 1 === 0 ? 0 : 2,
  }).format(price.amount);
}
