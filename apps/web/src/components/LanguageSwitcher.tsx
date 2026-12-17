"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useId, useRef, useState } from "react";
import { LocaleFlag, localeCodeLabel } from "@/components/LocaleFlag";
import { usePathname } from "@/i18n/navigation";
import { LOCALE_COOKIE, LOCALE_OPTIONS, type AppLocale } from "@/i18n/routing";

function ChevronIcon({ open }: { open: boolean }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden
      className={`h-4 w-4 text-white/70 transition-transform duration-200 ${open ? "rotate-180" : ""}`}
    >
      <path
        fillRule="evenodd"
        d="M5.23 7.21a.75.75 0 011.06.02L10 10.94l3.71-3.71a.75.75 0 111.06 1.06l-4.24 4.25a.75.75 0 01-1.06 0L5.21 8.29a.75.75 0 01.02-1.08z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function persistLocaleCookie(nextLocale: AppLocale) {
  const maxAge = 60 * 60 * 24 * 365;
  document.cookie = `${LOCALE_COOKIE}=${nextLocale};path=/;max-age=${maxAge};samesite=lax`;
}

export function LanguageSwitcher() {
  const locale = useLocale() as AppLocale;
  const pathname = usePathname();
  const t = useTranslations("language");
  const listboxId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const current =
    LOCALE_OPTIONS.find((option) => option.code === locale) ?? LOCALE_OPTIONS[0]!;

  function selectLocale(nextLocale: AppLocale) {
    setOpen(false);
    if (nextLocale === locale || busy) {
      return;
    }
    setBusy(true);
    persistLocaleCookie(nextLocale);
    const search = typeof window !== "undefined" ? window.location.search : "";
    const target = `${pathname}${search}`;
    window.location.assign(target);
  }

  useEffect(() => {
    if (!open) {
      return;
    }
    function onPointerDown(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listboxId}
        aria-label={t("label")}
        aria-busy={busy}
        disabled={busy}
        onClick={() => setOpen((value) => !value)}
        className="group flex items-center gap-2 rounded-full border border-white/20 bg-white/10 py-1.5 pl-2 pr-2.5 text-sm font-medium text-white shadow-sm backdrop-blur-md transition hover:border-white/35 hover:bg-white/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-fbx-primary/80 disabled:opacity-60"
      >
        <span className="overflow-hidden rounded-[4px] shadow-sm ring-1 ring-black/10">
          <LocaleFlag locale={current.code} className="h-[14px] w-[20px] object-cover" />
        </span>
        <span className="min-w-[1.5rem] tracking-wide">{localeCodeLabel(current.code)}</span>
        <ChevronIcon open={open} />
      </button>

      {open && (
        <ul
          id={listboxId}
          role="listbox"
          aria-label={t("label")}
          className="absolute right-0 z-[100] mt-2 min-w-[11rem] overflow-hidden rounded-xl border border-white/15 bg-zinc-950/95 p-1 shadow-2xl backdrop-blur-xl"
        >
          {LOCALE_OPTIONS.map((option) => {
            const selected = option.code === locale;
            return (
              <li key={option.code} role="option" aria-selected={selected}>
                <button
                  type="button"
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => selectLocale(option.code)}
                  className={`flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left text-sm transition ${
                    selected
                      ? "bg-fbx-primary/20 text-white"
                      : "text-white/90 hover:bg-white/10"
                  }`}
                >
                  <span className="shrink-0 overflow-hidden rounded-[4px] ring-1 ring-white/10">
                    <LocaleFlag
                      locale={option.code}
                      className="h-[14px] w-[20px] object-cover"
                    />
                  </span>
                  <span className="font-semibold tracking-wide">
                    {localeCodeLabel(option.code)}
                  </span>
                  <span
                    className={`ml-auto truncate text-xs ${selected ? "text-white/80" : "text-white/50"}`}
                  >
                    {option.label}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
