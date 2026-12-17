/** Where Firebase opens the link from the reset email (must be an authorized domain). */
export function passwordResetContinueUrl(): string {
  if (typeof window !== "undefined") {
    return `${window.location.origin}/reset-password`;
  }
  const site = process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "");
  return site ? `${site}/reset-password` : "http://localhost:3000/reset-password";
}
