import type { Price } from "./types";

export function formatDistance(km: number, locale: string): string {
  const value = new Intl.NumberFormat(locale, { maximumFractionDigits: km < 10 ? 1 : 0 }).format(km);
  return `${value} km`;
}

export function formatWhen(startsAt: Date, locale: string): string {
  const day = new Intl.DateTimeFormat(locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
  }).format(startsAt);
  const time = new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit" }).format(
    startsAt,
  );
  return `${day} · ${time}`;
}

export function formatDateRange(startsAt: Date, endsAt: Date, locale: string): string {
  const day = new Intl.DateTimeFormat(locale, { dateStyle: "full" }).format(startsAt);
  const time = new Intl.DateTimeFormat(locale, { hour: "2-digit", minute: "2-digit" });
  return `${day} · ${time.formatRange(startsAt, endsAt)}`;
}

export function formatPaidPrice(price: Extract<Price, { kind: "paid" }>, locale: string): string {
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency: price.currency,
    maximumFractionDigits: price.amount % 1 === 0 ? 0 : 2,
  }).format(price.amount);
}
