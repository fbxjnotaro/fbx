import { useEffect, useState } from "react";
import { fetchMyPlus } from "./plus-api";
import { usePlusEnabled } from "./use-plus-enabled";

/** Whether the account could still buy fbx Plus. Asked again on each page, since buying changes it. */
export function useOffersPlus(signedIn: boolean, pathname: string): boolean {
  const ask = usePlusEnabled() && signedIn;
  const [offers, setOffers] = useState(false);
  useEffect(() => {
    if (!ask) {
      return;
    }
    let live = true;
    fetchMyPlus().then(
      (mine) => {
        if (live) {
          setOffers(mine.interval === null && !mine.sees_offers);
        }
      },
      () => {
        if (live) {
          setOffers(false);
        }
      },
    );
    return () => {
      live = false;
    };
  }, [ask, pathname]);
  return ask && offers;
}
