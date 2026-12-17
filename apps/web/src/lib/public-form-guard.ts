export function isHoneypotTriggered(value: string): boolean {
  return value.trim().length > 0;
}

export async function verifyTurnstileWithApi(token: string | null): Promise<boolean> {
  if (process.env.NEXT_PUBLIC_TURNSTILE_DISABLED === "true") {
    return true;
  }
  if (!token?.trim()) {
    return false;
  }

  const response = await fetch("/api/auth/verify-turnstile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });

  if (!response.ok) {
    return false;
  }

  const data = (await response.json()) as { ok?: boolean };
  return data.ok === true;
}

const SUBMIT_COOLDOWN_MS = 800;
let lastSubmitAt = 0;

export function markSubmitAttempt(): boolean {
  const now = Date.now();
  if (now - lastSubmitAt < SUBMIT_COOLDOWN_MS) {
    return false;
  }
  lastSubmitAt = now;
  return true;
}
