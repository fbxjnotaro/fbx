import { useEffect, useState } from "react";
import { fetchOffers } from "./plus-api";

let answer: Promise<boolean> | null = null;

/** One request per page load: header, footer and menu all ask. A failed one is asked again. */
function plusEnabled(): Promise<boolean> {
  answer ??= fetchOffers(null).then(
    (offers) => offers.enabled,
    () => {
      answer = null;
      return false;
    },
  );
  return answer;
}

/** Whether to link to fbx Plus. False until Core says it is switched on. */
export function usePlusEnabled(): boolean {
  const [enabled, setEnabled] = useState(false);
  useEffect(() => {
    let live = true;
    void plusEnabled().then((value) => {
      if (live) {
        setEnabled(value);
      }
    });
    return () => {
      live = false;
    };
  }, []);
  return enabled;
}
