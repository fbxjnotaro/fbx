"use client";

import { useEffect, useState } from "react";
import { fetchSessionUser, type SessionUser } from "@/lib/auth-api";
import { SESSION_CHECK_EVENT } from "@/lib/core-api";

/** After this long the visitor gets a way out. The answer still counts when it comes. */
const SLOW_MS = 8000;

/** Core only issues a session to a verified account, so `signedIn` is always usable. */
export type AuthState =
  | { status: "checking" }
  | { status: "signedIn"; user: SessionUser }
  | { status: "signedOut" }
  /** Core did not answer, or not yet: nobody knows whether there is a session. */
  | { status: "failed" };

export function useAuthState(): AuthState {
  const [state, setState] = useState<AuthState>({ status: "checking" });

  useEffect(() => {
    let latest = 0;
    let slowTimer: number | undefined;

    function check() {
      const run = ++latest;
      const undecided = () => {
        if (run === latest) {
          setState((current) => (current.status === "signedIn" ? current : { status: "failed" }));
        }
      };
      window.clearTimeout(slowTimer);
      slowTimer = window.setTimeout(undecided, SLOW_MS);
      setState((current) => (current.status === "failed" ? { status: "checking" } : current));
      fetchSessionUser()
        .then((user) => {
          if (run === latest) {
            setState(user ? { status: "signedIn", user } : { status: "signedOut" });
          }
        }, undecided)
        .finally(() => {
          if (run === latest) {
            window.clearTimeout(slowTimer);
          }
        });
    }

    // "Back" can bring a page back as it was before signing out.
    function onPageShow(event: PageTransitionEvent) {
      if (event.persisted) {
        check();
      }
    }

    check();
    window.addEventListener("pageshow", onPageShow);
    window.addEventListener(SESSION_CHECK_EVENT, check);
    return () => {
      latest = -1;
      window.clearTimeout(slowTimer);
      window.removeEventListener("pageshow", onPageShow);
      window.removeEventListener(SESSION_CHECK_EVENT, check);
    };
  }, []);

  return state;
}
