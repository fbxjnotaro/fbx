"use client";

import { useState } from "react";
import { logout } from "@/lib/auth-api";

/** A full page load to the map, so nothing of the account stays in memory. */
export function useSignOut() {
  const [status, setStatus] = useState<"idle" | "working" | "failed">("idle");

  async function signOut() {
    setStatus("working");
    try {
      await logout();
    } catch {
      setStatus("failed");
      return;
    }
    window.location.replace("/explore");
  }

  return { signOut, status };
}
