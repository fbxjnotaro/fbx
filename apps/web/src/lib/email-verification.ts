import {
  ActionCodeSettings,
  User,
  applyActionCode,
  sendEmailVerification,
} from "firebase/auth";
import { getFirebaseAuth } from "@/lib/firebase";

/** Continue URL for verification emails (must be a Firebase authorized domain). */
export function emailVerificationContinueUrl(): string {
  if (typeof window !== "undefined") {
    return `${window.location.origin}/verify-email`;
  }
  const site = process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "");
  return site ? `${site}/verify-email` : "http://localhost:3000/verify-email";
}

function actionCodeSettings(): ActionCodeSettings {
  return {
    url: emailVerificationContinueUrl(),
    handleCodeInApp: true,
  };
}

/** Email/password accounts must verify inbox before app handoff. */
export function userNeedsEmailVerification(user: User | null): boolean {
  if (!user?.email || user.emailVerified) {
    return false;
  }
  return user.providerData.some((p) => p.providerId === "password");
}

export async function sendUserVerificationEmail(user: User): Promise<void> {
  await sendEmailVerification(user, actionCodeSettings());
}

export async function reloadUserVerificationStatus(): Promise<boolean> {
  const user = getFirebaseAuth().currentUser;
  if (!user) {
    return false;
  }
  await user.reload();
  return !userNeedsEmailVerification(getFirebaseAuth().currentUser);
}

export async function applyEmailVerificationCode(oobCode: string): Promise<void> {
  await applyActionCode(getFirebaseAuth(), oobCode);
  await getFirebaseAuth().currentUser?.reload();
}
