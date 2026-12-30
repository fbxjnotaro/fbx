import { coreRequest } from "@/lib/core-api";

export const ENTITY_TYPES = ["individual", "company"] as const;
export type EntityType = (typeof ENTITY_TYPES)[number];

export type CapabilityStatus = "active" | "pending" | "restricted" | "unsupported";

export type SellerAccount = {
  card_payments_status: CapabilityStatus;
  transfers_status: CapabilityStatus;
  /** Null when Stripe asks for nothing. */
  requirements_status: "eventually_due" | "currently_due" | "past_due" | null;
};

export type SellerTax = {
  legal_name: string | null;
  street: string | null;
  postal_code: string | null;
  city: string | null;
  uid: string | null;
  vat_rate_bps: number | null;
};

export type MySeller = {
  publishable_key: string;
  business: { id: string; title: string; entity_type: EntityType | null; tax: SellerTax } | null;
  account: SellerAccount | null;
};

export function fetchMySeller(): Promise<MySeller> {
  return coreRequest("/v1/sellers/me");
}

export function startSelling(title: string, entityType: EntityType): Promise<MySeller> {
  return coreRequest("/v1/sellers", {
    method: "POST",
    json: { title, entity_type: entityType },
  });
}

export function saveTaxDetails(businessId: string, tax: SellerTax): Promise<MySeller> {
  return coreRequest(`/v1/sellers/${businessId}/tax-details`, { method: "PUT", json: tax });
}

export async function fetchAccountSession(businessId: string): Promise<string> {
  const answer = await coreRequest<{ client_secret: string }>(
    `/v1/sellers/${businessId}/account-session`,
    { method: "POST" },
  );
  return answer.client_secret;
}

export function isActive(account: SellerAccount): boolean {
  return account.card_payments_status === "active" && account.transfers_status === "active";
}

export function needsDetails(account: SellerAccount): boolean {
  return (
    account.requirements_status === "currently_due" || account.requirements_status === "past_due"
  );
}
