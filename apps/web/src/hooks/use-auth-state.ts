"use client";

import { onAuthStateChanged, type User } from "firebase/auth";
import { useEffect, useState } from "react";
import { userNeedsEmailVerification } from "@/lib/email-verification";
import { getFirebaseAuth, isFirebaseConfigured } from "@/lib/firebase";

/** `signedIn` means a usable session: email/password accounts must have verified their inbox. */
export type AuthState =
  | { status: "checking" }
  | { status: "signedIn"; user: User }
  | { status: "signedOut" }
  | { status: "unconfigured" };

export function useAuthState(): AuthState {
  const [state, setState] = useState<AuthState>(() =>
    isFirebaseConfigured ? { status: "checking" } : { status: "unconfigured" },
  );

  useEffect(() => {
    if (!isFirebaseConfigured) {
      return;
    }
    return onAuthStateChanged(getFirebaseAuth(), (user) => {
      setState(
        user && !userNeedsEmailVerification(user)
          ? { status: "signedIn", user }
          : { status: "signedOut" },
      );
    });
  }, []);

  return state;
}
