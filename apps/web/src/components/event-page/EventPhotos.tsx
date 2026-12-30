"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { Link } from "@/i18n/navigation";
import { PLATFORM_NAMES, type PublicMedia } from "@/lib/event-page/api";
import styles from "./event-page.module.css";
import { PostFrame } from "./PostFrame";
import { PostLink } from "./PostLink";

export function EventPhotos({ media }: { media: PublicMedia[] }) {
  const t = useTranslations("eventPage.photos");
  const locale = useLocale();
  const [open, setOpen] = useState(false);
  if (media.length === 0) {
    return null;
  }
  if (open) {
    return (
      <div className={styles.posts}>
        {media.map((item) => (
          <PostFrame key={item.url} media={item} />
        ))}
      </div>
    );
  }
  const names = [...new Set(media.map((item) => PLATFORM_NAMES[item.platform]))];
  const platforms = new Intl.ListFormat(locale, { type: "conjunction" }).format(names);
  return (
    <div className={styles.photosClosed}>
      <button type="button" className={styles.primary} onClick={() => setOpen(true)}>
        {t("show")}
      </button>
      <div className={styles.postLinks}>
        {media.map((item, index) => (
          <PostLink
            key={item.url}
            media={item}
            number={media.length > 1 ? index + 1 : undefined}
          />
        ))}
      </div>
      <p className={styles.note}>
        {t("notice", { platforms })}{" "}
        <Link href="/privacy" className={styles.textLink}>
          {t("privacy")}
        </Link>
      </p>
    </div>
  );
}
