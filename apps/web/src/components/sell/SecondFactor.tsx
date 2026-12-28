"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type FormEvent } from "react";
import plusStyles from "@/components/plus/plus.module.css";
import {
  confirmApp,
  confirmEmailCode,
  createRecoveryCodes,
  isSecondFactorRequired,
  secondFactorErrorKey,
  sendEmailCode,
  verifyCode,
  type SecondFactor,
  type SecondFactorError,
} from "@/lib/sell/second-factor-api";
import styles from "./sell.module.css";

const PRIMARY = `${plusStyles.button} ${plusStyles.primary}`;

/** Runs one request at a time. `onLocked`: the code given earlier has run out meanwhile. */
function useRequest(onLocked: () => void) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<SecondFactorError | null>(null);

  async function run(request: () => Promise<void>) {
    if (busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await request();
    } catch (problem) {
      if (isSecondFactorRequired(problem)) {
        onLocked();
      } else {
        setError(secondFactorErrorKey(problem));
      }
    } finally {
      setBusy(false);
    }
  }

  return { busy, error, run };
}

function Problem({ error }: { error: SecondFactorError | null }) {
  const t = useTranslations("sell.secondFactor.errors");
  return error ? (
    <p className={plusStyles.problem} role="alert">
      {t(error)}
    </p>
  ) : null;
}

function CodeForm({
  label,
  submit,
  numeric = true,
  busy,
  error,
  onCode,
}: {
  label: string;
  submit: string;
  numeric?: boolean;
  busy: boolean;
  error: SecondFactorError | null;
  onCode: (code: string) => void;
}) {
  const id = useId();
  const [code, setCode] = useState("");

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    onCode(code);
  }

  return (
    <form onSubmit={onSubmit}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <input
        id={id}
        className={styles.textInput}
        value={code}
        maxLength={40}
        required
        autoComplete="one-time-code"
        inputMode={numeric ? "numeric" : "text"}
        autoCapitalize="none"
        spellCheck={false}
        onChange={(event) => setCode(event.target.value)}
      />
      <Problem error={error} />
      <div className={plusStyles.actions}>
        <button type="submit" className={PRIMARY} disabled={busy || code.trim() === ""}>
          {submit}
        </button>
      </div>
    </form>
  );
}

function RecoveryCodes({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const t = useTranslations("sell.secondFactor");
  return (
    <>
      <h3 className={plusStyles.panelTitle}>{t("recoveryTitle")}</h3>
      <p>{t("recoveryIntro")}</p>
      <ul className={styles.codes}>
        {codes.map((code) => (
          <li key={code}>{code}</li>
        ))}
      </ul>
      <div className={plusStyles.actions}>
        <button type="button" className={PRIMARY} onClick={onDone}>
          {t("recoverySaved")}
        </button>
      </div>
    </>
  );
}

function Setup({ onDone, onLocked }: { onDone: () => void; onLocked: () => void }) {
  const t = useTranslations("sell.secondFactor");
  const { busy, error, run } = useRequest(onLocked);
  const [emailed, setEmailed] = useState(false);
  const [app, setApp] = useState<{ secret: string; qr_image: string } | null>(null);
  const [codes, setCodes] = useState<string[] | null>(null);

  const sendEmail = () =>
    void run(async () => {
      await sendEmailCode();
      setEmailed(true);
    });

  if (codes) {
    return <RecoveryCodes codes={codes} onDone={onDone} />;
  }
  if (app) {
    return (
      <>
        <p>{t("scan")}</p>
        {/* eslint-disable-next-line @next/next/no-img-element -- a data URI made by Core */}
        <img className={styles.qr} src={app.qr_image} alt={t("qrAlt")} />
        <p className={plusStyles.muted}>{t("typeKey")}</p>
        <p className={styles.secret}>{app.secret.match(/.{1,4}/g)?.join(" ")}</p>
        <CodeForm
          key="app"
          label={t("appCode")}
          submit={t("turnOn")}
          busy={busy}
          error={error}
          onCode={(code) => void run(async () => setCodes(await confirmApp(code)))}
        />
      </>
    );
  }
  if (emailed) {
    return (
      <>
        <p>{t("emailSent")}</p>
        <CodeForm
          key="email"
          label={t("emailCode")}
          submit={t("continue")}
          busy={busy}
          error={error}
          onCode={(code) => void run(async () => setApp(await confirmEmailCode(code)))}
        />
        <button type="button" className={styles.linkButton} disabled={busy} onClick={sendEmail}>
          {t("sendAgain")}
        </button>
      </>
    );
  }
  return (
    <>
      <p>{t("setupIntro")}</p>
      <Problem error={error} />
      <div className={plusStyles.actions}>
        <button type="button" className={PRIMARY} disabled={busy} onClick={sendEmail}>
          {t("sendEmail")}
        </button>
      </div>
    </>
  );
}

/** Stands in for whatever needs a second factor until this browser has given one. */
export function SecondFactorPrompt({
  enabled,
  onChange,
}: {
  enabled: boolean;
  onChange: () => void;
}) {
  const t = useTranslations("sell.secondFactor");
  const { busy, error, run } = useRequest(onChange);
  if (!enabled) {
    return (
      <>
        <h2 className={plusStyles.panelTitle}>{t("setupTitle")}</h2>
        <Setup onDone={onChange} onLocked={onChange} />
      </>
    );
  }
  return (
    <>
      <h2 className={plusStyles.panelTitle}>{t("askTitle")}</h2>
      <p>{t("askIntro")}</p>
      <CodeForm
        label={t("askCode")}
        submit={t("continue")}
        numeric={false}
        busy={busy}
        error={error}
        onCode={(code) =>
          void run(async () => {
            await verifyCode(code);
            onChange();
          })
        }
      />
      <p className={plusStyles.muted}>{t("lostBoth")}</p>
    </>
  );
}

export function SecondFactorSettings({
  factor,
  onChange,
}: {
  factor: SecondFactor;
  onChange: () => void;
}) {
  const t = useTranslations("sell.secondFactor");
  const { busy, error, run } = useRequest(onChange);
  const [replacing, setReplacing] = useState(false);
  const [codes, setCodes] = useState<string[] | null>(null);

  function finish() {
    setReplacing(false);
    setCodes(null);
    onChange();
  }

  return (
    <section className={plusStyles.panel} aria-labelledby="second-factor">
      <h2 id="second-factor" className={plusStyles.panelTitle}>
        {t("manageTitle")}
      </h2>
      {codes ? (
        <RecoveryCodes codes={codes} onDone={finish} />
      ) : replacing ? (
        <Setup onDone={finish} onLocked={onChange} />
      ) : (
        <>
          <p>{t("codesLeft", { count: factor.recovery_codes_left })}</p>
          <Problem error={error} />
          <div className={plusStyles.actions}>
            <button
              type="button"
              className={plusStyles.button}
              onClick={() => setReplacing(true)}
              disabled={busy}
            >
              {t("newPhone")}
            </button>
            <button
              type="button"
              className={plusStyles.button}
              disabled={busy}
              onClick={() => void run(async () => setCodes(await createRecoveryCodes()))}
            >
              {t("newCodes")}
            </button>
          </div>
        </>
      )}
    </section>
  );
}
