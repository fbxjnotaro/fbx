import { useTranslations } from "next-intl";
import { PLATFORM_NAMES, type PublicMedia } from "@/lib/event-page/api";
import styles from "./event-page.module.css";

/** `number` tells two links apart. */
export function PostLink({ media, number }: { media: PublicMedia; number?: number }) {
  const t = useTranslations("eventPage.photos");
  return (
    <a className={styles.textLink} href={media.url} target="_blank" rel="noopener noreferrer">
      {t("openOn", { platform: PLATFORM_NAMES[media.platform] })}
      {number && ` (${number})`}
    </a>
  );
}
