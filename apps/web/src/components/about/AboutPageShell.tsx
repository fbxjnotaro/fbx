import type { ReactNode } from "react";
import { AnimatedBackground } from "@/components/AnimatedBackground";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";

export function AboutPageShell({
  header = <SiteHeader />,
  children,
}: {
  header?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      {header}
      <main className="relative z-10 mx-auto w-full max-w-5xl flex-1 px-6 py-12 md:px-12 md:py-16">
        {children}
      </main>
      <SiteFooter />
    </div>
  );
}
