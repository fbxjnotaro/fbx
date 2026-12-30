"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useId, useRef, useState, useSyncExternalStore } from "react";
import { Link } from "@/i18n/navigation";
import { eventPath } from "@/lib/event-page/api";
import type { OrganizerEvent } from "@/lib/events/organizer-api";
import { parseTimeZone } from "@/lib/map-home/events-api";
import { formatDateRange } from "@/lib/map-home/format";
import styles from "./events.module.css";

/** Only an event with a public page that is still to come. */
export function canPromote(event: OrganizerEvent): boolean {
  return event.status === "published" && event.has_page && new Date(event.ends_at) > new Date();
}

/** Instagram takes JPEG; the server draws PNG. */
async function loadPicture(url: string): Promise<File> {
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Event picture responded ${response.status}`);
  }
  const bitmap = await createImageBitmap(await response.blob());
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  canvas.getContext("2d")?.drawImage(bitmap, 0, 0);
  const jpeg = await new Promise<Blob | null>((done) => canvas.toBlob(done, "image/jpeg", 0.92));
  if (!jpeg) {
    throw new Error("The browser made no JPEG");
  }
  return new File([jpeg], "event-instagram.jpg", { type: "image/jpeg" });
}

type Picture = { attempt: number; file: File; url: string } | { attempt: number; file: null };

const subscribeNever = () => () => {};

/** A touch screen that can hand a picture to another app. Desktop share menus have no Instagram. */
function sharesPictures(): boolean {
  const probe = new File([], "probe.jpg", { type: "image/jpeg" });
  return (
    window.matchMedia("(pointer: coarse)").matches && !!navigator.canShare?.({ files: [probe] })
  );
}

/** Instagram has no way to post for somebody else without its API: fbx prepares, they publish. */
export function ShareInstagram({
  event,
  onClose,
}: {
  event: OrganizerEvent;
  onClose: () => void;
}) {
  const t = useTranslations("events.share");
  const locale = useLocale();
  const titleId = useId();
  const captionId = useId();
  const dialog = useRef<HTMLDialogElement>(null);
  const phone = useSyncExternalStore(subscribeNever, sharesPictures, () => false);
  const [attempt, setAttempt] = useState(0);
  const [loaded, setLoaded] = useState<Picture | null>(null);
  const [result, setResult] = useState<"copied" | "copyFailed" | "shareFailed" | null>(null);
  const [caption, setCaption] = useState(() =>
    t("caption", {
      title: event.name,
      date: formatDateRange(
        {
          startsAt: new Date(event.starts_at),
          endsAt: new Date(event.ends_at),
          // As on the event page and the picture.
          timeZone: parseTimeZone(event.timezone),
          isAllDay: event.is_all_day,
        },
        locale,
      ),
      venue: event.location,
      link: new URL(eventPath(event.id), window.location.origin).href,
    }),
  );
  const picture = loaded?.attempt === attempt ? loaded : null;

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  // Made before the tap: a phone opens its share menu only right after one.
  useEffect(() => {
    let live = true;
    let url: string | null = null;
    loadPicture(`/api/event-image/${event.id}?format=instagram&lang=${locale}`)
      .then((file) => {
        if (live) {
          url = URL.createObjectURL(file);
          setLoaded({ attempt, file, url });
        }
      })
      .catch(() => live && setLoaded({ attempt, file: null }));
    return () => {
      live = false;
      if (url) {
        URL.revokeObjectURL(url);
      }
    };
  }, [attempt, event.id, locale]);

  async function copy(): Promise<boolean> {
    try {
      await navigator.clipboard.writeText(caption);
      setResult("copied");
      return true;
    } catch {
      setResult("copyFailed");
      return false;
    }
  }

  async function share(file: File) {
    // Not awaited before sharing, which has to follow the tap.
    const copying = copy();
    try {
      await navigator.share({ files: [file] });
    } catch (error) {
      // Closing the share menu is not a failure.
      if (!(error instanceof DOMException && error.name === "AbortError")) {
        await copying;
        setResult("shareFailed");
      }
    }
  }

  const steps = phone ? "phoneSteps" : "computerSteps";

  return (
    <dialog
      ref={dialog}
      className={styles.dialog}
      aria-labelledby={titleId}
      onClose={onClose}
      onClick={(click) => {
        if (click.target === click.currentTarget) {
          click.currentTarget.close();
        }
      }}
    >
      <div className={styles.dialogBody}>
        <div className={styles.dialogHead}>
          <h2 id={titleId} className={styles.sectionTitle}>
            {t("title")}
          </h2>
          <button type="button" className={styles.button} onClick={() => dialog.current?.close()}>
            {t("close")}
          </button>
        </div>
        {picture === null && (
          <p className={styles.state} role="status">
            {t("loading")}
          </p>
        )}
        {picture && picture.file === null && (
          <p className={styles.banner} role="alert">
            {t("imageFailed")}{" "}
            <button
              type="button"
              className={styles.button}
              onClick={() => setAttempt((value) => value + 1)}
            >
              {t("retry")}
            </button>
          </p>
        )}
        {picture?.file && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={picture.url}
            alt={t("image", { title: event.name })}
            width={1080}
            height={1350}
            className={styles.shareImage}
          />
        )}
        <label htmlFor={captionId} className={styles.label}>
          {t("captionLabel")}
        </label>
        <textarea
          id={captionId}
          className={`${styles.input} ${styles.caption}`}
          value={caption}
          onChange={(change) => setCaption(change.target.value)}
        />
        <ol className={styles.shareSteps}>
          <li>{t(`${steps}.s1`)}</li>
          <li>{t(`${steps}.s2`)}</li>
          <li>{t(`${steps}.s3`)}</li>
        </ol>
        <div className={styles.actions}>
          {phone && picture?.file && (
            <button
              type="button"
              className={`${styles.button} ${styles.primary}`}
              onClick={() => void share(picture.file)}
            >
              {t("share")}
            </button>
          )}
          {picture?.file && (
            <a
              href={picture.url}
              download={picture.file.name}
              className={`${styles.button} ${phone ? "" : styles.primary}`}
            >
              {t("download")}
            </a>
          )}
          <button type="button" className={styles.button} onClick={() => void copy()}>
            {t("copy")}
          </button>
        </div>
        <p className={styles.hint} aria-live="polite">
          {result && t(result)}
        </p>
        <p className={`${styles.dialogText} ${styles.spaced}`}>
          {t("after")} <Link href={`/events/${event.id}/edit`}>{t("addLink")}</Link>
        </p>
      </div>
    </dialog>
  );
}
