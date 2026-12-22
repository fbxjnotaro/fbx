"use client";

import { Link, usePathname } from "@/i18n/navigation";
import { useTranslations } from "next-intl";
import { useEffect, useId, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { CookieCategoryControls } from "@/components/CookieCategoryControls";
import { CookieSettingsControl } from "@/components/CookieSettingsControl";
import {
  OPEN_CONSENT_EVENT,
  focusCookiesControl,
  hasPublicFooter,
  isMapHomePath,
  readConsent,
  subscribeConsent,
  writeConsent,
  type CookieConsent,
} from "@/lib/cookie-consent";

type Panel =
  | { kind: "closed" }
  | { kind: "prompt" }
  | { kind: "customize"; draft: boolean; fromPrompt: boolean };

function consentSnapshot(): CookieConsent | null {
  return readConsent();
}

function serverConsent(): null {
  return null;
}

function subscribeClient(): () => void {
  return () => {};
}

function clientSnapshot(): boolean {
  return true;
}

function serverClient(): boolean {
  return false;
}

export function CookieConsentBar() {
  const t = useTranslations("cookies");
  const pathname = usePathname();
  const titleId = useId();
  const descId = useId();
  const cardRef = useRef<HTMLDivElement>(null);
  const consent = useSyncExternalStore(subscribeConsent, consentSnapshot, serverConsent);
  const isClient = useSyncExternalStore(subscribeClient, clientSnapshot, serverClient);
  const [override, setOverride] = useState<Panel | null>(null);
  const restoreFocus = useRef(false);
  const mapHome = isMapHomePath(pathname);
  const light = mapHome;
  const showFallbackControl =
    isClient && consent !== null && !hasPublicFooter(pathname) && !mapHome;

  const panel: Panel = useMemo(() => {
    if (!isClient) {
      return { kind: "closed" };
    }
    if (override) {
      if (override.kind === "closed" && consent === null) {
        return { kind: "prompt" };
      }
      return override;
    }
    if (consent === null) {
      return { kind: "prompt" };
    }
    return { kind: "closed" };
  }, [isClient, override, consent]);

  useEffect(() => {
    function onOpen() {
      const current = readConsent();
      setOverride({
        kind: "customize",
        draft: current?.preferences === true,
        fromPrompt: false,
      });
    }
    window.addEventListener(OPEN_CONSENT_EVENT, onOpen);
    return () => window.removeEventListener(OPEN_CONSENT_EVENT, onOpen);
  }, []);

  useEffect(() => {
    if (panel.kind !== "closed") {
      cardRef.current?.focus();
      return;
    }
    if (restoreFocus.current) {
      restoreFocus.current = false;
      focusCookiesControl();
    }
  }, [panel.kind, consent, showFallbackControl]);

  useEffect(() => {
    const root = document.documentElement;
    if (panel.kind === "closed") {
      root.removeAttribute("data-cookie-consent");
      root.style.removeProperty("--cookie-card-space");
      return;
    }
    const card = cardRef.current;
    if (!card) {
      return;
    }
    const syncSpace = () => {
      const height = Math.ceil(card.getBoundingClientRect().height);
      root.setAttribute("data-cookie-consent", "open");
      root.style.setProperty("--cookie-card-space", `${height + 24}px`);
    };
    syncSpace();
    const observer = new ResizeObserver(syncSpace);
    observer.observe(card);
    return () => {
      observer.disconnect();
      root.removeAttribute("data-cookie-consent");
      root.style.removeProperty("--cookie-card-space");
    };
  }, [panel.kind]);

  useEffect(() => {
    if (panel.kind === "closed") {
      return;
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && panel.kind === "customize") {
        event.preventDefault();
        if (panel.fromPrompt) {
          setOverride({ kind: "prompt" });
        } else {
          setOverride({ kind: "closed" });
        }
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [panel]);

  function decide(preferences: boolean) {
    writeConsent(preferences);
    restoreFocus.current = true;
    setOverride({ kind: "closed" });
  }

  const visible = panel.kind !== "closed";
  const offsetExplore = pathname === "/explore";
  const cardTone = light
    ? "border-fbx-line bg-white/95 text-fbx-ink"
    : "border-white/15 bg-zinc-950/95 text-white";
  const action = light
    ? "min-h-11 min-w-11 flex-1 rounded-lg border border-fbx-ink/40 px-1.5 py-2 text-center text-sm font-semibold leading-tight text-fbx-ink hover:bg-fbx-ink/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fbx-ink sm:px-2"
    : "min-h-11 min-w-11 flex-1 rounded-lg border border-white/40 px-1.5 py-2 text-center text-sm font-semibold leading-tight text-white hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white sm:px-2";
  const linkClass = light
    ? "font-medium text-fbx-ink underline underline-offset-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fbx-ink"
    : "font-medium text-white underline underline-offset-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white";

  return (
    <>
      {showFallbackControl && (
        <div className="fixed right-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-40">
          <CookieSettingsControl
            className={
              light
                ? "min-h-11 min-w-11 rounded-lg border border-fbx-line bg-white px-3 text-sm font-medium text-fbx-ink shadow focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fbx-ink"
                : "min-h-11 min-w-11 rounded-lg border border-white/15 bg-zinc-950/95 px-3 text-sm font-medium text-white shadow focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
            }
          />
        </div>
      )}
      {visible && (
        <div
          ref={cardRef}
          role="dialog"
          aria-labelledby={titleId}
          aria-describedby={descId}
          tabIndex={-1}
          className={`fixed z-[1200] rounded-xl border p-3 shadow-2xl backdrop-blur-md outline-none sm:p-4 ${cardTone} ${
            offsetExplore
              ? "bottom-[calc(4.25rem+env(safe-area-inset-bottom))] left-3 w-[min(22.5rem,calc(100vw-4.25rem))] min-[721px]:bottom-[max(1rem,env(safe-area-inset-bottom))] min-[721px]:left-4 min-[721px]:w-[min(22.5rem,calc(100vw-1.5rem))]"
              : mapHome
                ? "bottom-[max(0.75rem,env(safe-area-inset-bottom))] left-3 w-[min(22.5rem,calc(100vw-4.25rem))] min-[721px]:left-4 min-[721px]:w-[min(22.5rem,calc(100vw-1.5rem))]"
                : "bottom-[max(0.75rem,env(safe-area-inset-bottom))] left-3 right-3 w-auto min-[1100px]:left-auto min-[1100px]:right-4 min-[1100px]:w-[min(22.5rem,calc(100vw-1.5rem))]"
          }`}
        >
          <h2 id={titleId} className="text-base font-semibold">
            {panel.kind === "customize" ? t("customizeTitle") : t("title")}
          </h2>
          <p
            id={descId}
            className={`mt-2 text-sm leading-snug sm:leading-relaxed ${light ? "text-fbx-ink/90" : "text-white/90"}`}
          >
            {panel.kind === "customize" ? t("customizeIntro") : t("intro")}{" "}
            <Link href="/cookies" className={linkClass}>
              {t("cookiesLink")}
            </Link>
            {" · "}
            <Link href="/privacy" className={linkClass}>
              {t("privacyLink")}
            </Link>
          </p>
          <p className="sr-only" aria-live="polite">
            {panel.kind === "customize" ? t("customizeOpened") : ""}
          </p>
          {panel.kind === "prompt" && (
            <div className="mt-3 flex flex-row gap-2 sm:mt-4">
              <button type="button" className={action} onClick={() => decide(true)}>
                {t("accept")}
              </button>
              <button type="button" className={action} onClick={() => decide(false)}>
                {t("reject")}
              </button>
              <button
                type="button"
                className={action}
                onClick={() =>
                  setOverride({
                    kind: "customize",
                    draft: false,
                    fromPrompt: true,
                  })
                }
              >
                {t("customize")}
              </button>
            </div>
          )}
          {panel.kind === "customize" && (
            <div className="mt-3 flex flex-col gap-3 sm:mt-4">
              <CookieCategoryControls
                preferences={panel.draft}
                onPreferencesChange={(draft) =>
                  setOverride({ kind: "customize", draft, fromPrompt: panel.fromPrompt })
                }
                tone={light ? "light" : "dark"}
              />
              <button type="button" className={action} onClick={() => decide(panel.draft)}>
                {t("save")}
              </button>
            </div>
          )}
        </div>
      )}
    </>
  );
}
