import { AnimatedBackground } from "@/components/AnimatedBackground";
import { LocaleKeyedChildren } from "@/components/LocaleKeyedChildren";
import { ResetPasswordForm } from "@/components/ResetPasswordForm";
import { SiteHeader } from "@/components/SiteHeader";

export default function ResetPasswordPage() {
  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 flex flex-1 items-center justify-center px-6 py-12">
        <LocaleKeyedChildren>
          <ResetPasswordForm />
        </LocaleKeyedChildren>
      </main>
    </div>
  );
}
