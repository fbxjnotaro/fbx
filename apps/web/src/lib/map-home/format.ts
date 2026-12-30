import type { DiscoveryEvent, Price } from "./types";

export function formatDistance(km: number, locale: string): string {
  const value = new Intl.NumberFormat(locale, { maximumFractionDigits: km < 10 ? 1 : 0 }).format(km);
  return `${value} km`;
}

type EventTime = Pick<DiscoveryEvent, "startsAt" | "endsAt" | "timeZone" | "isAllDay">;

export function formatWhen(event: EventTime, locale: string): string {
  const { startsAt, timeZone } = event;
  const day = new Intl.DateTimeFormat(locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone,
  }).format(startsAt);
  if (event.isAllDay) {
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
  if (event.isAllDay) {
    return sameDay ? day.format(startsAt) : day.formatRange(startsAt, lastMoment);
  }
  if (!sameDay) {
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
