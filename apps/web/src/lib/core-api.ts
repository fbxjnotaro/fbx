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

export const SESSION_CHECK_EVENT = "fbx:check-session";

/** Asks every `useAuthState` on the page to check the session again. */
export function requestSessionCheck(): void {
  window.dispatchEvent(new Event(SESSION_CHECK_EVENT));
}

/** Core answers same-origin under /v1 (Next rewrite), so the HttpOnly session cookie travels by itself. */
export async function coreRequest<T>(
  path: string,
  init: { method?: string; json?: unknown; body?: FormData; signal?: AbortSignal } = {},
): Promise<T> {
  const headers: Record<string, string> = {};
  // Local/demo only: Core honours it with AUTH_ALLOW_TEST_HEADER and prefers a real session cookie.
  const devUid = process.env.NEXT_PUBLIC_DEV_TEST_UID;
  if (devUid) {
    headers["X-Test-Uid"] = devUid;
  }
  if (init.json !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const method = init.method ?? "GET";
  const response = await fetch(path, {
    method,
    headers,
    credentials: "same-origin",
    body: init.json !== undefined ? JSON.stringify(init.json) : init.body,
    signal: init.signal,
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      errors?: RowError[];
      detail?: unknown;
    } | null;
    // The session ended while the page was open. Not after a write: leaving would lose what was typed.
    if (response.status === 401 && method === "GET" && path !== "/v1/me") {
      requestSessionCheck();
    }
    throw new CoreApiError(
      response.status,
      Array.isArray(body?.errors) ? body.errors : [],
      typeof body?.detail === "string" ? body.detail : `Core responded ${response.status}`,
    );
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}
