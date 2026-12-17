import { userNeedsEmailVerification } from "@/lib/email-verification";
import { getFirebaseAuth } from "@/lib/firebase";

/** Thrown when Core API custom-token exchange fails (not a Google/Firebase login failure). */
export class AuthHandoffError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "AuthHandoffError";
    this.status = status;
  }
}

export function isAuthHandoffError(err: unknown): err is AuthHandoffError {
  return err instanceof AuthHandoffError;
}

/** Thrown when email/password user has not confirmed their inbox yet. */
export class EmailNotVerifiedError extends Error {
  constructor() {
    super("email_not_verified");
    this.name = "EmailNotVerifiedError";
  }
}

export function isEmailNotVerifiedError(err: unknown): err is EmailNotVerifiedError {
  return err instanceof EmailNotVerifiedError;
}

/**
 * After Firebase login on Next.js, mint a custom token via Core API and open Flutter web.
 * Required because :3000 and :8080 do not share Firebase Auth storage (different origins).
 */
export async function redirectToFlutterApp(appBaseUrl: string): Promise<void> {
  const base = appBaseUrl.replace(/\/$/, "");
  const auth = getFirebaseAuth();
  const user = auth.currentUser;

  if (!user) {
    window.location.href = `${base}/`;
    return;
  }

  await user.reload();
  if (userNeedsEmailVerification(user)) {
    throw new EmailNotVerifiedError();
  }

  const apiUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");
  if (!apiUrl) {
    throw new AuthHandoffError(
      "NEXT_PUBLIC_API_URL is not set. Add it to web/.env.local (e.g. http://localhost:8000).",
    );
  }

  const idToken = await user.getIdToken();
  let response: Response;
  try {
    response = await fetch(`${apiUrl}/v1/auth/custom-token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: idToken }),
    });
  } catch {
    throw new AuthHandoffError(
      `Cannot reach Core API at ${apiUrl}. Start it with: cd core && docker compose up`,
    );
  }

  if (!response.ok) {
    const bodyText = await response.text();
    if (
      response.status === 403 &&
      bodyText.toLowerCase().includes("email_not_verified")
    ) {
      throw new EmailNotVerifiedError();
    }
    const detail = bodyText.slice(0, 200);
    throw new AuthHandoffError(
      `Core API handoff failed (${response.status}). Check firebase-service-account.json and GOOGLE_APPLICATION_CREDENTIALS in core/.env. ${detail}`,
      response.status,
    );
  }

  const data = (await response.json()) as { custom_token: string };
  const target = new URL(`${base}/dashboard`);
  target.searchParams.set("fbx_token", data.custom_token);
  window.location.href = target.toString();
}
