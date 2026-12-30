import { CoreApiError, coreRequest } from "@/lib/core-api";

export const PASSWORD_MIN_LENGTH = 12;

export type SessionUser = {
  id: string;
  email: string | null;
  display_name: string | null;
  email_verified: boolean;
  role: "common" | "partner" | "admin";
};

function post<T = unknown>(path: string, json: unknown): Promise<T> {
  return coreRequest<T>(path, { method: "POST", json });
}

const LOGOUT_TIMEOUT_MS = 15_000;

/** Null when there is no session cookie or it expired. Throws when Core cannot be reached. */
export async function fetchSessionUser(): Promise<SessionUser | null> {
  try {
    return await coreRequest<SessionUser>("/v1/me");
  } catch (error) {
    if (error instanceof CoreApiError && error.status === 401) {
      return null;
    }
    throw error;
  }
}

export function login(email: string, password: string): Promise<SessionUser> {
  return post("/v1/auth/login", { email, password });
}

export async function register(email: string, password: string): Promise<void> {
  await post("/v1/auth/register", { email, password });
}

export async function logout(): Promise<void> {
  await coreRequest("/v1/auth/logout", {
    method: "POST",
    signal: AbortSignal.timeout(LOGOUT_TIMEOUT_MS),
  });
}

export async function resendVerification(email: string): Promise<void> {
  await post("/v1/auth/verify-email/resend", { email });
}

export async function verifyEmail(token: string): Promise<void> {
  await post("/v1/auth/verify-email", { token });
}

export async function requestPasswordReset(email: string): Promise<void> {
  await post("/v1/auth/password-reset", { email });
}

export async function confirmPasswordReset(token: string, password: string): Promise<void> {
  await post("/v1/auth/password-reset/confirm", { token, password });
}

/** Reads `token` from the URL fragment, which browsers never send to a server or write to its logs. */
export function tokenFromHash(): string | null {
  return new URLSearchParams(window.location.hash.slice(1)).get("token");
}

const ERROR_KEYS: Record<string, string> = {
  invalid_credentials: "errors.invalidCredential",
  email_not_verified: "errors.emailNotVerified",
  password_too_weak: "errors.weakPassword",
  invalid_email: "errors.invalidEmail",
  reset_token_invalid: "errors.invalidResetLink",
  verification_invalid: "errors.verifyEmailLinkInvalid",
  provider_unavailable: "errors.googleUnavailable",
  google_ticket_invalid: "errors.googleExpired",
  account_exists: "errors.googleAccountExists",
  terms_required: "errors.termsRequired",
  name_required: "errors.googleNameRequired",
  identity_taken: "errors.googleIdentityTaken",
  provider_already_linked: "errors.googleAlreadyLinked",
};

/** Message key under `auth` for a failed auth call; Core puts its error code in `detail`. */
export function authErrorKey(err: unknown): string | null {
  if (err instanceof CoreApiError) {
    return err.status === 429 ? "errors.tooManyRequests" : (ERROR_KEYS[err.message] ?? null);
  }
  return err instanceof TypeError ? "errors.networkFailed" : null;
}

export function isEmailNotVerified(err: unknown): boolean {
  return err instanceof CoreApiError && err.message === "email_not_verified";
}
