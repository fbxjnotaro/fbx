"use client";

import { SiteHeader } from "@/components/SiteHeader";
import { useAuthState } from "@/hooks/use-auth-state";

export function PricingHeader() {
  return <SiteHeader signedIn={useAuthState().status === "signedIn"} />;
}
