"use client";

import { useEffect, useState } from "react";
import { fetchSessionUser, type SessionUser } from "@/lib/auth-api";

/** Core only issues a session to a verified account, so `signedIn` is always usable. */
export type AuthState =
  | { status: "checking" }
  | { status: "signedIn"; user: SessionUser }
  | { status: "signedOut" };

export function useAuthState(): AuthState {
  const [state, setState] = useState<AuthState>({ status: "checking" });

  useEffect(() => {
    let cancelled = false;
    void fetchSessionUser().then((user) => {
      if (!cancelled) {
        setState(user ? { status: "signedIn", user } : { status: "signedOut" });
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  return state;
}
