"use client";

import { useEffect, useEffectEvent } from "react";

const MARK = "fbxOverlay";

const marked = () => (window.history.state as Record<string, unknown> | null)?.[MARK] === true;

/** One step back at a time: `history.back()` takes effect later. */
let leaving = false;

function dropStep() {
  if (leaving || !marked()) {
    return;
  }
  leaving = true;
  window.addEventListener("popstate", () => (leaving = false), { once: true });
  window.history.back();
}

/** While `open`, the phone's back button closes what covers the screen instead of leaving the page. */
export function useBackCloses(open: boolean, onClose: () => void): void {
  const close = useEffectEvent(onClose);

  useEffect(() => {
    if (!open) {
      // Closed on screen: also drop the extra step in the history.
      dropStep();
      return;
    }
    if (!marked()) {
      window.history.pushState({ ...window.history.state, [MARK]: true }, "");
    }
    const onPopState = () => {
      if (!marked()) {
        close();
      }
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, [open]);
}
