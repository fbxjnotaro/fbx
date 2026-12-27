"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type FormEvent } from "react";
import type { AddressSaveResult } from "@/lib/map-home/use-profile";
import { MapHomeDialog } from "./MapHomeDialog";
import styles from "./map-home.module.css";

type Saving = "idle" | "saving" | Exclude<AddressSaveResult, "saved">;

export function AddressInvite({
  open,
  body,
  onClose,
  onSave,
}: {
  open: boolean;
  /** Why the address is asked for. Defaults to the map without location access. */
  body?: string;
  onClose: () => void;
  onSave: (address: string) => Promise<AddressSaveResult>;
}) {
  const t = useTranslations("mapHome.address");
  const titleId = useId();
  const inputId = useId();
  const [address, setAddress] = useState("");
  const [saving, setSaving] = useState<Saving>("idle");

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = address.trim();
    if (!trimmed) {
      return;
    }
    setSaving("saving");
    const result = await onSave(trimmed);
    if (result === "saved") {
      setSaving("idle");
      onClose();
    } else {
      setSaving(result);
    }
  }

  const failed = saving === "notFound" || saving === "failed";

  return (
    <MapHomeDialog open={open} onClose={onClose} labelledBy={titleId}>
      <h2 id={titleId} className={styles.dialogTitle}>
        {t("title")}
      </h2>
      <p className={styles.hint}>{body ?? t("body")}</p>
      <form className={styles.dialogSection} onSubmit={onSubmit}>
        <label htmlFor={inputId} className={styles.dialogLabel}>
          {t("label")}
        </label>
        <input
          id={inputId}
          className={styles.textInput}
          value={address}
          maxLength={200}
          autoComplete="street-address"
          placeholder={t("placeholder")}
          aria-invalid={failed}
          onChange={(event) => setAddress(event.target.value)}
        />
        <p className={`${styles.hint} ${failed ? styles.hintError : ""}`} aria-live="polite">
          {saving !== "idle" && t(saving)}
        </p>
        <div className={styles.dialogFooter}>
          <button type="button" className={styles.chip} onClick={onClose}>
            {t("later")}
          </button>
          <button
            type="submit"
            className={`${styles.chip} ${styles.primary}`}
            disabled={saving === "saving" || address.trim() === ""}
          >
            {t("save")}
          </button>
        </div>
      </form>
    </MapHomeDialog>
  );
}
