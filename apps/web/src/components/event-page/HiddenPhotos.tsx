import { useTranslations } from "next-intl";
import type { EventMedia } from "@/lib/events/organizer-api";
import { looksPrivate } from "@/lib/event-page/api";
import styles from "./event-page.module.css";

/** For the owner only: why a photo is not on the page. */
export function HiddenPhotos({ media }: { media: EventMedia[] | null }) {
  const t = useTranslations("eventPage.photos.hidden");
  if (!media || media.length === 0) {
    return null;
  }
  return (
    <div className={styles.hiddenPhotos}>
      {media.map((item) => (
        <p key={item.url}>
          <strong>{t(item.status === "rejected" ? "rejected" : "pending")}</strong>{" "}
          <a className={styles.textLink} href={item.url} target="_blank" rel="noopener noreferrer">
            {t("post")}
          </a>
          {looksPrivate(item.url) && <span>{t("private")}</span>}
        </p>
      ))}
      <p className={styles.note}>{t("onlyYou")}</p>
    </div>
  );
}
