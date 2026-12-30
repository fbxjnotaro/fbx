"use client";

import { useSyncExternalStore } from "react";

/** Phones, tablets and narrow windows. The style sheets use the same two conditions. */
const TOUCH = "(max-width: 720px), (pointer: coarse)";

function subscribe(onChange: () => void): () => void {
  const query = window.matchMedia(TOUCH);
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
}

/** Whether the app-like layout for touch screens is on. False while server-rendering. */
export function useTouchLayout(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(TOUCH).matches,
    () => false,
  );
}
