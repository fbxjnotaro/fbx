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

export function formatWhen(event: EventTime, locale: string): string {
  const { startsAt, timeZone } = event;
  const day = new Intl.DateTimeFormat(locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone,
  }).format(startsAt);
  if (event.isAllDay && !hasHours(startsAt, event.endsAt, timeZone)) {
    return day;
  }
  const time = new Intl.DateTimeFormat(locale, {
    hour: "2-digit",
    minute: "2-digit",
    timeZone,
  }).format(startsAt);
  return `${day} · ${time}`;
}

export function formatDateRange(event: EventTime, locale: string): string {
  const { startsAt, endsAt, timeZone } = event;
  const day = new Intl.DateTimeFormat(locale, { dateStyle: "full", timeZone });
  // An all-day event that ends at midnight does not reach into the next day.
  const lastMoment = new Date(Math.max(startsAt.getTime(), endsAt.getTime() - 1));
  const sameDay = day.format(startsAt) === day.format(lastMoment);
  const allDay = event.isAllDay ? ALL_DAY[locale.slice(0, 2)] ?? ALL_DAY.en : null;
  if (allDay && !hasHours(startsAt, endsAt, timeZone)) {
    return sameDay ? day.format(startsAt) : day.formatRange(startsAt, lastMoment);
  }
  if (!sameDay) {
    const range = new Intl.DateTimeFormat(locale, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone,
    }).formatRange(startsAt, endsAt);
    return allDay ? `${allDay} · ${range}` : range;
  }
  const time = new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit", timeZone });
  const hours = `${time.format(startsAt)} – ${time.format(endsAt)}`;
  return [day.format(startsAt), allDay, hours].filter(Boolean).join(" · ");
}

export function formatPaidPrice(price: Extract<Price, { kind: "paid" }>, locale: string): string {
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency: price.currency,
    maximumFractionDigits: price.amount % 1 === 0 ? 0 : 2,
  }).format(price.amount);
}
