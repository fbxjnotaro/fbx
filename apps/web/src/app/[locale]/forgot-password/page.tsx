import { AnimatedBackground } from "@/components/AnimatedBackground";
import { ForgotPasswordForm } from "@/components/ForgotPasswordForm";
import { LocaleKeyedChildren } from "@/components/LocaleKeyedChildren";
import { SiteHeader } from "@/components/SiteHeader";

export default function ForgotPasswordPage() {
  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 flex flex-1 items-center justify-center px-6 py-12">
        <LocaleKeyedChildren>
          <ForgotPasswordForm />
        </LocaleKeyedChildren>
      </main>
    </div>
  );
}
