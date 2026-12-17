import { FirebaseError } from "firebase/app";

const ERROR_KEYS: Record<string, string> = {
  "auth/email-already-in-use": "errors.emailInUse",
  "auth/invalid-email": "errors.invalidEmail",
  "auth/weak-password": "errors.weakPassword",
  "auth/user-not-found": "errors.userNotFound",
  "auth/wrong-password": "errors.wrongPassword",
  "auth/invalid-credential": "errors.invalidCredential",
  "auth/too-many-requests": "errors.tooManyRequests",
  "auth/popup-closed-by-user": "errors.popupClosed",
  "auth/popup-blocked": "errors.popupBlocked",
  "auth/cancelled-popup-request": "errors.popupClosed",
  "auth/unauthorized-domain": "errors.unauthorizedDomain",
  "auth/account-exists-with-different-credential":
    "errors.accountExistsDifferent",
  "auth/operation-not-allowed": "errors.operationNotAllowed",
  "auth/network-request-failed": "errors.networkFailed",
  "auth/invalid-action-code": "errors.invalidResetLink",
  "auth/expired-action-code": "errors.invalidResetLink",
};

export function getAuthErrorKey(err: unknown): string | null {
  if (err instanceof FirebaseError && ERROR_KEYS[err.code]) {
    return ERROR_KEYS[err.code]!;
  }
  return null;
}

/** @deprecated Prefer getAuthErrorKey + useTranslations in UI */
export function getAuthErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return fallback;
}
