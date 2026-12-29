import { coreRequest } from "@/lib/core-api";
import type { LatLng } from "@/lib/map-home/types";

export type Plan = "month" | "year";

export type PlusOffers = {
  /** False while fbx Plus is switched off in Core. */
  enabled: boolean;
  currency: string;
  prices: { interval: Plan; amount_cents: number }[];
  /** Null while payments are not configured, so there is nothing to buy. */
  publishable_key: string | null;
  minimum_events: number;
  /** All of fbx has enough events with an offer. The zone does not matter. */
  sale_open: boolean;
  /** Events with an offer in the next 90 days, compared with `minimum_events`. */
  sale_count: number;
  /** Every upcoming date on the map, wherever it is. */
  totals: { free_entry: number; free_offer: number };
  /** Only for a signed-in account that sent a point. */
  zone: { count: number } | null;
};

/** `interval` is null when the account has no fbx Plus subscription. */
export type MyPlus = {
  active: boolean;
  sees_offers: boolean;
  interval: Plan | null;
  current_period_end: string | null;
  cancel_at_period_end: boolean;
  payment_failed: boolean;
};

export type Card = {
  brand: string | null;
  last4: string | null;
  exp_month: number | null;
  exp_year: number | null;
};

export type CardIntent = { client_secret: string; intent: "payment" | "setup" };

/** Core counts from a point rounded the same way, so nothing more precise leaves the browser. */
export function roundedPoint({ lat, lng }: LatLng): { lat: string; lng: string } {
  return { lat: lat.toFixed(1), lng: lng.toFixed(1) };
}

export function fetchOffers(point: LatLng | null): Promise<PlusOffers> {
  const query = point ? `?${new URLSearchParams(roundedPoint(point))}` : "";
  return coreRequest(`/v1/plus/offers${query}`);
}

export function fetchMyPlus(): Promise<MyPlus> {
  return coreRequest("/v1/plus/me");
}

/** Client secret of the first payment. */
export async function startCheckout(interval: Plan): Promise<string> {
  const answer = await coreRequest<{ client_secret: string }>("/v1/plus/checkout", {
    method: "POST",
    json: { interval },
  });
  return answer.client_secret;
}

export function cancelPlus(): Promise<MyPlus> {
  return coreRequest("/v1/plus/cancel", { method: "POST" });
}

export function resumePlus(): Promise<MyPlus> {
  return coreRequest("/v1/plus/resume", { method: "POST" });
}

export function fetchCard(): Promise<Card> {
  return coreRequest("/v1/plus/payment-method");
}

export function startCardChange(): Promise<CardIntent> {
  return coreRequest("/v1/plus/payment-method", { method: "POST" });
}

export function saveCard(setupIntentId: string): Promise<void> {
  return coreRequest("/v1/plus/payment-method", {
    method: "PUT",
    json: { setup_intent_id: setupIntentId },
  });
}
