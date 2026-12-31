const KEY = "fbx.returnTo.v1";
const LIFETIME_MS = 60 * 60 * 1000;
const ALLOWED =
  /^\/(?:plus(?:\/checkout\?plan=(?:month|year)(?:&lat=-?[\d.]+&lng=-?[\d.]+)?)?|events|dashboard|adminx7ua\/fotos|tickets\/[0-9a-f-]{36}|orders\/[0-9a-f-]{36})$/;

/**
 * Keeps the chosen plan or page through log in, sign up, Google and the verification e-mail,
 * which can open in another tab. Any other path is ignored.
 */
export function rememberReturn(path: string): void {
  if (!ALLOWED.test(path)) {
    return;
  }
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ path, until: Date.now() + LIFETIME_MS }));
  } catch {
    // Without storage the visitor lands on the map and can open the prices again.
  }
}

export function forgetReturn(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    return;
  }
}

/** Where a fresh session goes. */
export function pathAfterLogin(): string {
  try {
    const saved = JSON.parse(window.localStorage.getItem(KEY) ?? "null") as {
      path?: unknown;
      until?: unknown;
    } | null;
    if (
      typeof saved?.path === "string" &&
      ALLOWED.test(saved.path) &&
      typeof saved.until === "number" &&
      saved.until > Date.now()
    ) {
      return saved.path;
    }
  } catch {
    return "/explore";
  }
  return "/explore";
}
