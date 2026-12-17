import { AnimatedBackground } from "@/components/AnimatedBackground";
import { AuthForm } from "@/components/AuthForm";
import { LocaleKeyedChildren } from "@/components/LocaleKeyedChildren";
import { SiteHeader } from "@/components/SiteHeader";

export default function SignupPage() {
  return (
    <div className="relative flex min-h-screen flex-col">
      <AnimatedBackground />
      <SiteHeader />
      <main className="relative z-10 flex flex-1 items-center justify-center px-6 py-12">
        <LocaleKeyedChildren>
          <AuthForm mode="signup" />
        </LocaleKeyedChildren>
      </main>
    </div>
  );
}
