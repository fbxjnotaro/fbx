"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { eventPath } from "@/lib/event-page/api";
import styles from "./event-page.module.css";

/** The share menu of the phone; without one, the link is copied. */
export function useShareEvent(pageId: string, title: string) {
  const [result, setResult] = useState<"copied" | "failed" | null>(null);
  const link = () => new URL(eventPath(pageId), window.location.origin).href;

  async function copy() {
    try {
      await navigator.clipboard.writeText(link());
      setResult("copied");
    } catch {
      setResult("failed");
    }
  }

  async function share() {
    if (!navigator.share) {
      return copy();
    }
    try {
      await navigator.share({ title, url: link() });
    } catch (error) {
      // Closing the share menu is not a failure.
      if (!(error instanceof DOMException && error.name === "AbortError")) {
        await copy();
      }
    }
  }

  return { share, copy, result, link };
}

export function ShareEvent({ pageId, title }: { pageId: string; title: string }) {
  const t = useTranslations("eventPage.share");
  const { share, copy, result, link } = useShareEvent(pageId, title);

  return (
    <div className={styles.share}>
      <button type="button" className={styles.secondary} onClick={() => void share()}>
        {t("share")}
      </button>
      <button type="button" className={styles.secondary} onClick={() => void copy()}>
        {t("copy")}
      </button>
      <p className={styles.shareResult} aria-live="polite">
        {result === "copied" && t("copied")}
        {result === "failed" && t("failed", { link: link() })}
      </p>
    </div>
  );
}
