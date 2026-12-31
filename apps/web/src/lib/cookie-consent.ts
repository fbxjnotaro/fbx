export const CONSENT_STORAGE_KEY = "fbx.cookieConsent.v1";
export const COOKIES_CONTROL_ID = "fbx-cookie-settings";
export const OPEN_CONSENT_EVENT = "fbx:openCookieConsent";

export type CookieConsent = {
  version: 1;
  preferences: boolean;
  decidedAt: string;
};

const listeners = new Set<() => void>();
let cachedRaw: string | null | undefined;
let cachedConsent: CookieConsent | null = null;

function isIsoTimestamp(value: string): boolean {
  return value.length > 0 && !Number.isNaN(Date.parse(value));
}

export function parseConsent(raw: string | null): CookieConsent | null {
  if (!raw) {
    return null;
  }
  try {
    const value = JSON.parse(raw) as Partial<CookieConsent>;
    if (
      value !== null &&
      typeof value === "object" &&
      value.version === 1 &&
      typeof value.preferences === "boolean" &&
      typeof value.decidedAt === "string" &&
      isIsoTimestamp(value.decidedAt)
    ) {
      return {
        version: 1,
        preferences: value.preferences,
        decidedAt: value.decidedAt,
      };
    }
  } catch {
    return null;
  }
  return null;
}

function readRaw(): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    return window.localStorage.getItem(CONSENT_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function readConsent(): CookieConsent | null {
  const raw = readRaw();
  if (raw !== cachedRaw) {
    cachedRaw = raw;
    cachedConsent = parseConsent(raw);
  }
  return cachedConsent;
}

function notify(): void {
  listeners.forEach((listener) => listener());
}

export function writeConsent(preferences: boolean): CookieConsent {
  const record: CookieConsent = {
    version: 1,
    preferences,
    decidedAt: new Date().toISOString(),
  };
  try {
    const raw = JSON.stringify(record);
    window.localStorage.setItem(CONSENT_STORAGE_KEY, raw);
    cachedRaw = raw;
    cachedConsent = record;
  } catch {
    cachedRaw = undefined;
    cachedConsent = record;
  }
  notify();
  return record;
}

export function subscribeConsent(listener: () => void): () => void {
  listeners.add(listener);
  if (typeof window !== "undefined") {
    window.addEventListener("storage", listener);
  }
  return () => {
    listeners.delete(listener);
    if (typeof window !== "undefined") {
      window.removeEventListener("storage", listener);
    }
  };
}

export function openCookieConsent(): void {
  if (typeof window === "undefined") {
    return;
  }
  window.dispatchEvent(new Event(OPEN_CONSENT_EVENT));
}

export function focusCookiesControl(): void {
  if (typeof window === "undefined") {
    return;
  }
  const control = document.getElementById(COOKIES_CONTROL_ID);
  control?.focus();
}

const APP_PATHS = [
  "/explore",
  "/dashboard",
  "/events",
  "/plus",
  "/profile",
  "/account",
  "/sell",
  "/tickets",
  "/orders",
];

/** Pages of the app itself: light, and with the cookie settings in their own menu. */
export function isMapHomePath(pathname: string): boolean {
  return APP_PATHS.some((path) => pathname === path || pathname.startsWith(`${path}/`));
}

export function hasPublicFooter(pathname: string): boolean {
  return (
    pathname === "/" ||
    pathname.startsWith("/e/") ||
    pathname === "/about" ||
    pathname === "/pricing" ||
    pathname === "/privacy" ||
    pathname === "/terms" ||
    pathname === "/cookies"
  );
}
