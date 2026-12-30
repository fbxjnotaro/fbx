import { CoreApiError, coreRequest } from "@/lib/core-api";

export type ClosureBlock = "admin" | "business" | "membership" | "no_email";

export type ClosureStatus = {
  /** Why this account cannot be closed here. Null: it can. */
  blocked_by: ClosureBlock | null;
  events: number;
  plus: boolean;
  plus_paid_until: string | null;
  /** Paid tickets for events that have not ended. */
  tickets: number;
  payments: boolean;
};

const BASE = "/v1/auth/account-closure";

export function fetchClosureStatus(): Promise<ClosureStatus> {
  return coreRequest(BASE);
}

export async function sendClosureCode(locale: string): Promise<void> {
  await coreRequest(BASE, { method: "POST", json: { locale } });
}

/** Deletes the signed-in account. Core reads which one from the session, never from here. */
export async function confirmClosure(code: string, locale: string): Promise<void> {
  await coreRequest(`${BASE}/confirm`, { method: "POST", json: { code, locale } });
}

export type ClosureError = "codeInvalid" | "codeExpired" | "tooMany" | "signedOut" | "failed";

/** Message key under `account.close.errors`. */
export function closureErrorKey(error: unknown): ClosureError {
  if (!(error instanceof CoreApiError)) {
    return "failed";
  }
  if (error.message === "code_invalid") {
    return "codeInvalid";
  }
  if (error.message === "code_expired") {
    return "codeExpired";
  }
  return error.status === 429 ? "tooMany" : error.status === 401 ? "signedOut" : "failed";
}
