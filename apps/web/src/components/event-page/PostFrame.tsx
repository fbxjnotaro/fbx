"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { PLATFORM_NAMES, type PublicMedia } from "@/lib/event-page/api";
import styles from "./event-page.module.css";

const INSTAGRAM_ORIGIN = "https://www.instagram.com";

/** Instagram tells the page around it how tall the post is. */
function measuredHeight(data: unknown): number | null {
  try {
    const message = (typeof data === "string" ? JSON.parse(data) : data) as {
      type?: unknown;
      details?: { height?: unknown };
    } | null;
    const height = message?.type === "MEASURE" ? message.details?.height : null;
    return typeof height === "number" && height > 200 ? Math.min(height, 1400) : null;
  } catch {
    return null;
  }
}

/** Rendering it connects the browser to the platform, so mount it only after a click. */
export function PostFrame({ media }: { media: PublicMedia }) {
  const t = useTranslations("eventPage.photos");
  const ref = useRef<HTMLIFrameElement>(null);
  const [height, setHeight] = useState<number | null>(null);
  const platform = PLATFORM_NAMES[media.platform];

  useEffect(() => {
    function onMessage(event: MessageEvent) {
      if (event.origin === INSTAGRAM_ORIGIN && event.source === ref.current?.contentWindow) {
        setHeight((current) => measuredHeight(event.data) ?? current);
      }
    }
    window.addEventListener("message", onMessage);
    return () => window.removeEventListener("message", onMessage);
  }, []);

  return (
    <figure className={styles.post}>
      <iframe
        ref={ref}
        src={media.embed_url}
        title={t("frameTitle", { platform })}
        className={styles.frame}
        data-platform={media.platform}
        style={height ? { height } : undefined}
        // YouTube refuses to play without the address of the site around it.
        referrerPolicy="strict-origin-when-cross-origin"
        // The post may run and open its own site, but not send this page elsewhere.
        sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-presentation"
        allow="encrypted-media; picture-in-picture; fullscreen"
      />
      <figcaption>
        <a className={styles.textLink} href={media.url} target="_blank" rel="noopener noreferrer">
          {t("openOn", { platform })}
        </a>
      </figcaption>
    </figure>
  );
}
