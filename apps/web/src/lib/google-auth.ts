import { coreRequest } from "@/lib/core-api";

export type GooglePending = {
  outcome: "signup" | "link_required";
  email: string | null;
  name: string | null;
  email_trusted: boolean;
};

export type GoogleReturn = {
  status: string;
  ticket: string | null;
};

const STATUSES = [
  "signed_in",
  "signup",
  "link_required",
  "cancelled",
  "unavailable",
  "expired",
  "account_unavailable",
  "identity_taken",
];

let returnRead = false;

/**
 * Once per page load: the router keeps the first URL of the page, hash included, and can
 * bring it back on a later visit to /login.
 */
export function readGoogleReturn(): GoogleReturn | null {
  if (returnRead) {
    return null;
  }
  returnRead = true;
  const params = new URLSearchParams(window.location.hash.slice(1));
  const status = params.get("google");
  if (!status || !STATUSES.includes(status)) {
    return null;
  }
  const url = new URL(window.location.href);
  url.hash = "";
  window.history.replaceState(null, "", url);
  return { status, ticket: params.get("ticket") };
}

export async function startGoogle(locale: string): Promise<void> {
  const result = await coreRequest<{ authorize_url: string }>("/v1/auth/google/start", {
    method: "POST",
    json: { locale },
  });
  window.location.assign(result.authorize_url);
}

export function fetchGooglePending(ticket: string): Promise<GooglePending> {
  return coreRequest<GooglePending>("/v1/auth/google/pending", {
    method: "POST",
    json: { ticket },
  });
}

export function completeGoogleSignup(body: {
  ticket: string;
  name: string;
  email: string;
  accept_terms: boolean;
}) {
  return coreRequest("/v1/auth/google/signup", { method: "POST", json: body });
}

export function linkGoogle(body: { ticket: string; email: string; password: string }) {
  return coreRequest("/v1/auth/google/link", { method: "POST", json: body });
}
