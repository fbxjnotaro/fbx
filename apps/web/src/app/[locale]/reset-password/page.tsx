import { Suspense } from "react";
import { AnimatedBackground } from "@/components/AnimatedBackground";
import { LocaleKeyedChildren } from "@/components/LocaleKeyedChildren";
import { ResetPasswordForm } from "@/components/ResetPasswordForm";
import { SiteHeader } from "@/components/SiteHeader";

function ResetPasswordFallback() {
  return (
    <div className="w-full max-w-md rounded-2xl border border-white/10 bg-black/40 p-8 text-center text-white/80">
      …
    </div>
  );
}

export default function ResetPasswordPage() {
  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 flex flex-1 items-center justify-center px-6 py-12">
        <LocaleKeyedChildren>
          <Suspense fallback={<ResetPasswordFallback />}>
            <ResetPasswordForm />
          </Suspense>
        </LocaleKeyedChildren>
      </main>
    </div>
  );
}
