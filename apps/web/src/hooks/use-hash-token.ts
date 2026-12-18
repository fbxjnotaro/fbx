"use client";

import { useSyncExternalStore } from "react";
import { tokenFromHash } from "@/lib/auth-api";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

/** `token` from the URL fragment: undefined while server-rendering, null when the link carries none. */
export function useHashToken(): string | null | undefined {
  return useSyncExternalStore(subscribe, tokenFromHash, () => undefined);
}
