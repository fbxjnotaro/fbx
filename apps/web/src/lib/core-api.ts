import { getFirebaseAuth, isFirebaseConfigured } from "@/lib/firebase";

/** Core's validation error item: `row` is set for bulk rows, `field` names the input key. */
export type RowError = { row: number | null; field: string | null; message: string };

export class CoreApiError extends Error {
  readonly status: number;
  readonly errors: RowError[];

  constructor(status: number, errors: RowError[], message: string) {
    super(message);
    this.name = "CoreApiError";
    this.status = status;
    this.errors = errors;
  }
}

export function coreUrl(path: string): string {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");
  if (!apiUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not set");
  }
  return `${apiUrl}${path}`;
}

/**
 * Firebase ID token for the signed-in user. Without one, local/demo stacks can set
 * NEXT_PUBLIC_DEV_TEST_UID, which Core honours only when AUTH_ALLOW_TEST_HEADER=true.
 */
async function authHeaders(): Promise<Record<string, string>> {
  const user = isFirebaseConfigured ? getFirebaseAuth().currentUser : null;
  if (user) {
    return { Authorization: `Bearer ${await user.getIdToken()}` };
  }
  const devUid = process.env.NEXT_PUBLIC_DEV_TEST_UID;
  return devUid ? { "X-Test-Uid": devUid } : {};
}

export async function coreRequest<T>(
  path: string,
  init: { method?: string; json?: unknown; body?: FormData } = {},
): Promise<T> {
  const headers = await authHeaders();
  if (init.json !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const response = await fetch(coreUrl(path), {
    method: init.method ?? "GET",
    headers,
    body: init.json !== undefined ? JSON.stringify(init.json) : init.body,
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      errors?: RowError[];
      detail?: unknown;
    } | null;
    throw new CoreApiError(
      response.status,
      Array.isArray(body?.errors) ? body.errors : [],
      typeof body?.detail === "string" ? body.detail : `Core responded ${response.status}`,
    );
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}
