/** Cloudflare Turnstile site key (public). Test key works locally without a Cloudflare account. */
export const turnstileSiteKey =
  process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY ??
  "1x00000000000000000000AA";

export const turnstileEnabled =
  process.env.NEXT_PUBLIC_TURNSTILE_DISABLED !== "true";
