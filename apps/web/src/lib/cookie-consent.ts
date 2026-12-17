/** Same key as Flutter `COOKIESACCEPTED` in `lib/utils/constants.dart` */
export const COOKIES_ACCEPTED_KEY = "cookiesAccepted";

export function hasAcceptedCookies(): boolean {
  if (typeof window === "undefined") {
    return false;
  }
  try {
    return localStorage.getItem(COOKIES_ACCEPTED_KEY) === "true";
  } catch {
    return false;
  }
}

export function setCookiesAccepted(): void {
  try {
    localStorage.setItem(COOKIES_ACCEPTED_KEY, "true");
  } catch {
    // Private browsing / blocked storage
  }
}
