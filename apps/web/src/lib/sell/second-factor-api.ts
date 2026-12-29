import { CoreApiError, coreRequest } from "@/lib/core-api";

export type SecondFactor = {
  enabled: boolean;
  /** This browser gave a code recently enough for the seller area. */
  verified: boolean;
  recovery_codes_left: number;
};

const BASE = "/v1/auth/second-factor";

export function fetchSecondFactor(): Promise<SecondFactor> {
  return coreRequest(BASE);
}

export async function sendEmailCode(): Promise<void> {
  await coreRequest(`${BASE}/setup`, { method: "POST" });
}

export function confirmEmailCode(code: string): Promise<{ secret: string; qr_image: string }> {
  return coreRequest(`${BASE}/setup/email`, { method: "POST", json: { code } });
}

export async function confirmApp(code: string): Promise<string[]> {
  const answer = await coreRequest<{ recovery_codes: string[] }>(`${BASE}/setup/app`, {
    method: "POST",
    json: { code },
  });
  return answer.recovery_codes;
}

export async function verifyCode(code: string): Promise<void> {
  await coreRequest(`${BASE}/verify`, { method: "POST", json: { code } });
}

export async function createRecoveryCodes(): Promise<string[]> {
  const answer = await coreRequest<{ recovery_codes: string[] }>(`${BASE}/recovery-codes`, {
    method: "POST",
  });
  return answer.recovery_codes;
}

export function isSecondFactorRequired(error: unknown): boolean {
  return error instanceof CoreApiError && error.message === "second_factor_required";
}

export type SecondFactorError =
  | "codeInvalid"
  | "locked"
  | "expired"
  | "tooMany"
  | "emailNotVerified"
  | "unavailable"
  | "failed";

const ERROR_KEYS: Record<string, SecondFactorError | undefined> = {
  code_invalid: "codeInvalid",
  second_factor_locked: "locked",
  setup_expired: "expired",
  email_not_verified: "emailNotVerified",
  second_factor_unavailable: "unavailable",
};

/** Message key under `sell.secondFactor.errors`. */
export function secondFactorErrorKey(error: unknown): SecondFactorError {
  if (!(error instanceof CoreApiError)) {
    return "failed";
  }
  return ERROR_KEYS[error.message] ?? (error.status === 429 ? "tooMany" : "failed");
}
