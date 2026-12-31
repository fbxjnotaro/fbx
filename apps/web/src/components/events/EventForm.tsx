"use client";

import dynamic from "next/dynamic";
import { flushSync } from "react-dom";
import { useLocale, useTranslations } from "next-intl";
import { useCallback, useEffect, useId, useRef, useState, useSyncExternalStore, type FormEvent } from "react";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import { Link, useRouter } from "@/i18n/navigation";
import { LOCALE_OPTIONS, type AppLocale } from "@/i18n/routing";
import { CoreApiError, coreRequest } from "@/lib/core-api";
import {
  ORGANIZER_STATUSES,
  createEvent,
  getEvent,
  updateEvent,
  wallTime,
  type EventMedia,
  type EventPayload,
  type EventStatus,
  type OrganizerEvent,
  type WallTime,
} from "@/lib/events/organizer-api";
import { looksPrivate } from "@/lib/event-page/api";
import { hasHours } from "@/lib/map-home/format";
import { geocodePlace } from "@/lib/map-home/location";
import { EVENT_KINDS, type EventKind } from "@/lib/map-home/types";
import { fetchTicketOptions, type TicketOptions } from "@/lib/tickets/tickets-api";
import {
  TicketFields,
  ticketMode,
  ticketPayload,
  ticketValues,
  useTicketError,
  type TicketValues,
} from "./TicketFields";
import styles from "./events.module.css";

const PinMap = dynamic(() => import("./PinMap"), { ssr: false });

/** Core answers in English; these are the ones an organizer meets on this form. */
const CORE_ERRORS: Record<string, "pinRequired" | "addressNotFound" | "endAfterStart"> = {
  "Required to publish a public event on the map": "pinRequired",
  "Could not resolve this address to map coordinates": "addressNotFound",
  "Must be after from_datetime": "endAfterStart",
};


function nextDay(date: string, days = 1): string {
  const day = new Date(`${date}T00:00:00Z`);
  day.setUTCDate(day.getUTCDate() + days);
  return day.toISOString().slice(0, 10);
}

/** The day an event's last hour belongs to: a midnight end does not reach into the next day. */
function lastDay(from: string, to: string): string {
  const end = to.slice(0, 10);
  return to.endsWith("T00:00") && end > from.slice(0, 10) ? nextDay(end, -1) : end;
}

/** While all-day, a time nobody has typed yet is left empty: "2027-01-09T". */
function withoutHours(values: FormValues): FormValues {
  return {
    ...values,
    is_all_day: true,
    from_datetime: `${values.from_datetime.slice(0, 10)}T`,
    to_datetime: `${lastDay(values.from_datetime, values.to_datetime)}T`,
  };
}

function withHours(values: FormValues): FormValues {
  return {
    ...values,
    is_all_day: false,
    from_datetime: `${values.from_datetime.slice(0, 10)}T${values.from_datetime.slice(11) || "18:00"}`,
    to_datetime: `${values.to_datetime.slice(0, 10)}T${values.to_datetime.slice(11) || "19:00"}`,
  };
}

/** Only a draft can lack hours; it is stored from midnight to the midnight after. */
function storedTimes(values: FormValues): [string, string] {
  const { from_datetime: from, to_datetime: to } = values;
  if (!values.is_all_day) {
    return [from, to];
  }
  return [
    `${from.slice(0, 10)}T${from.slice(11) || "00:00"}`,
    to.slice(11) ? to : `${nextDay(to.slice(0, 10))}T00:00`,
  ];
}

type FormValues = {
  title: string;
  description: string;
  kind: EventKind | "";
  tags: string;
  source_locale: AppLocale;
  location: string;
  latitude: string;
  longitude: string;
  from_datetime: string;
  to_datetime: string;
  timezone: string;
  is_all_day: boolean;
  member_limit: string;
  price: string;
  currency: string;
  free_entry: boolean;
  free_food: boolean;
  free_drink: boolean;
  free_offer: string;
  is_public: boolean;
  status: EventStatus;
  media_urls: [string, string];
  media_rules_accepted: boolean;
  tickets: TicketValues;
};

const INLINE_ERROR_FIELDS = new Set([
  "title",
  "description",
  "kind",
  "tags",
  "source_locale",
  "location",
  "latitude",
  "longitude",
  "from_datetime",
  "to_datetime",
  "timezone",
  "member_limit",
  "price_cents",
  "currency",
  "free_entry",
  "free_offer",
  "media_urls",
  "status",
  "tickets",
  "ticket_url",
  "commission_bps",
]);

/** The save bar must not cover the message. */
function showError(banner: HTMLElement | null) {
  banner?.scrollIntoView({ block: "nearest" });
}

/** On phones and tablets the form is asked in steps. The number is the step a field is on. */
const STEP_COUNT = 5;
const PRICE_STEP = 2;
const FIELD_STEPS: Record<string, number> = {
  from_datetime: 1,
  to_datetime: 1,
  timezone: 1,
  location: 1,
  latitude: 1,
  longitude: 1,
  member_limit: PRICE_STEP,
  price_cents: PRICE_STEP,
  currency: PRICE_STEP,
  free_entry: PRICE_STEP,
  free_offer: PRICE_STEP,
  tickets: PRICE_STEP,
  ticket_url: PRICE_STEP,
  commission_bps: PRICE_STEP,
  media_urls: 3,
  status: 4,
};

type Geocode =
  | { status: "idle" | "searching" | "notFound" | "failed" }
  | { status: "found"; address: string };

const subscribeNever = () => () => {};
const NO_ZONES: readonly string[] = [];
let clientZones: readonly string[] | null = null;

function browserTimeZones(): readonly string[] {
  clientZones ??= Intl.supportedValuesOf("timeZone");
  return clientZones;
}

function useIsClient(): boolean {
  return useSyncExternalStore(subscribeNever, () => true, () => false);
}

function newEventValues(locale: AppLocale): FormValues {
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const start = new Date();
  start.setDate(start.getDate() + 7);
  start.setHours(18, 0, 0, 0);
  const end = new Date(start.getTime() + 60 * 60 * 1000);
  return {
    title: "",
    description: "",
    kind: "",
    tags: "",
    source_locale: locale,
    location: "",
    latitude: "",
    longitude: "",
    from_datetime: wallTime(start.toISOString(), timezone),
    to_datetime: wallTime(end.toISOString(), timezone),
    timezone,
    is_all_day: false,
    member_limit: "0",
    price: "0",
    currency: "CHF",
    free_entry: true,
    free_food: false,
    free_drink: false,
    free_offer: "",
    is_public: true,
    status: "published",
    media_urls: ["", ""],
    media_rules_accepted: false,
    tickets: ticketValues(null),
  };
}

function valuesFromEvent(event: OrganizerEvent): FormValues {
  const values: FormValues = {
    title: event.name,
    description: event.description,
    kind: event.kind ?? "",
    tags: event.tags.join(", "),
    source_locale: event.source_locale,
    location: event.location,
    latitude: event.latitude === null ? "" : String(event.latitude),
    longitude: event.longitude === null ? "" : String(event.longitude),
    from_datetime: wallTime(event.starts_at, event.timezone),
    to_datetime: wallTime(event.ends_at, event.timezone),
    timezone: event.timezone,
    is_all_day: event.is_all_day,
    member_limit: String(event.member_limit),
    price: event.price_cents === null ? "" : (event.price_cents / 100).toFixed(2),
    currency: event.currency,
    free_entry: event.free_entry,
    free_food: event.free_food ?? false,
    free_drink: event.free_drink ?? false,
    free_offer: event.free_offer ?? "",
    is_public: event.is_public,
    status: event.status,
    media_urls: [event.media?.[0]?.url ?? "", event.media?.[1]?.url ?? ""],
    media_rules_accepted: false,
    // A published event without tickets only shows its price. A draft is asked before it is published.
    tickets: ticketValues(
      event.tickets,
      event.status !== "draft" && event.price_cents ? "none" : "",
    ),
  };
  const noHours =
    event.is_all_day &&
    !hasHours(new Date(event.starts_at), new Date(event.ends_at), event.timezone);
  return noHours ? withoutHours(values) : values;
}

function toPayload(values: FormValues, withTickets: boolean): EventPayload {
  const priceUnknown = values.price.trim() === "" && !values.free_entry;
  const priceCents = priceUnknown ? null : Math.round(Number(values.price || 0) * 100);
  const coordinate = (value: string) => (value.trim() === "" ? null : Number(value));
  const [from, to] = storedTimes(values);
  return {
    title: values.title.trim(),
    description: values.description.trim(),
    kind: values.kind || null,
    tags: values.tags,
    source_locale: values.source_locale,
    location: values.location.trim(),
    latitude: coordinate(values.latitude),
    longitude: coordinate(values.longitude),
    from_datetime: from as WallTime,
    to_datetime: to as WallTime,
    timezone: values.timezone,
    is_all_day: values.is_all_day,
    member_limit: Number(values.member_limit || 0),
    price_cents: priceCents,
    currency: values.currency.trim().toUpperCase(),
    free_entry: priceCents === 0 && values.free_entry,
    free_food: values.free_food,
    free_drink: values.free_drink,
    free_offer: values.free_food || values.free_drink ? values.free_offer.trim() : "",
    is_public: values.is_public,
    status: values.status,
    media_urls: values.media_urls,
    media_rules_accepted: values.media_rules_accepted,
    ...(withTickets ? { tickets: ticketPayload(values.tickets, (priceCents ?? 0) > 0) } : {}),
  };
}

export function NewEventForm({ returnHref = "/events" }: { returnHref?: string }) {
  const t = useTranslations("events");
  const locale = useLocale() as AppLocale;
  if (!useIsClient()) {
    return (
      <EventFormFrame title={t("form.newTitle")} returnHref={returnHref}>
        <p className={styles.state}>{t("form.loading")}</p>
      </EventFormFrame>
    );
  }
  return (
    <EventFormFrame title={t("form.newTitle")} returnHref={returnHref}>
      <EventFields
        initial={newEventValues(locale)}
        media={[]}
        eventId={null}
        ownerId={null}
        returnHref={returnHref}
      />
    </EventFormFrame>
  );
}

type LoadState =
  | { status: "loading" }
  | { status: "failed"; signIn: boolean }
  | { status: "ready"; event: OrganizerEvent };

export function EditEventForm({
  eventId,
  returnHref = "/events",
}: {
  eventId: string;
  returnHref?: string;
}) {
  const t = useTranslations("events");
  const [loaded, setLoaded] = useState<{ id: string; state: LoadState } | null>(null);
  const state: LoadState = loaded?.id === eventId ? loaded.state : { status: "loading" };

  useEffect(() => {
    let live = true;
    getEvent(eventId)
      .then((event) => live && setLoaded({ id: eventId, state: { status: "ready", event } }))
      .catch((error: unknown) => {
        const signIn = error instanceof CoreApiError && error.status === 401;
        if (live) {
          setLoaded({ id: eventId, state: { status: "failed", signIn } });
        }
      });
    return () => {
      live = false;
    };
  }, [eventId]);

  return (
    <EventFormFrame title={t("form.editTitle")} returnHref={returnHref}>
      {state.status === "loading" && <p className={styles.state}>{t("form.loading")}</p>}
      {state.status === "failed" && (
        <p className={styles.banner} role="alert">
          {state.signIn ? t("errors.signIn") : t("errors.notFound")}
        </p>
      )}
      {state.status === "ready" && (
        <EventFields
          initial={valuesFromEvent(state.event)}
          media={state.event.media ?? []}
          eventId={eventId}
          ownerId={state.event.owner_id ?? null}
          returnHref={returnHref}
        />
      )}
    </EventFormFrame>
  );
}

function EventFormFrame({
  title,
  returnHref,
  children,
}: {
  title: string;
  returnHref: string;
  children: React.ReactNode;
}) {
  const t = useTranslations("events.form");
  return (
    <main className={styles.page}>
      <Link href={returnHref} className={styles.backLink}>
        ← {t("back")}
      </Link>
      <h1 className={styles.title}>{title}</h1>
      {children}
    </main>
  );
}

function EventFields({
  initial,
  media,
  eventId,
  ownerId,
  returnHref,
}: {
  initial: FormValues;
  media: readonly EventMedia[];
  eventId: string | null;
  ownerId: string | null;
  returnHref: string;
}) {
  const t = useTranslations("events");
  const tKinds = useTranslations("mapHome.kinds");
  const locale = useLocale();
  const router = useRouter();
  const formId = useId();
  const zones = useSyncExternalStore(subscribeNever, browserTimeZones, () => NO_ZONES);
  const [values, setValues] = useState(initial);
  const touch = useTouchLayout();
  const formRef = useRef<HTMLFormElement>(null);
  const stepRef = useRef<HTMLDivElement>(null);
  const [step, setStep] = useState(0);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [geocode, setGeocode] = useState<Geocode>({ status: "idle" });
  // Set once a new event is stored as a draft, so saving again updates it.
  const [savedId, setSavedId] = useState(eventId);
  // Coordinates typed by hand stay when the address changes.
  const [typedPin, setTypedPin] = useState(false);
  const [selling, setSelling] = useState<(TicketOptions & { mine: boolean }) | null>(null);
  const [sellingFailed, setSellingFailed] = useState(false);

  const loadSelling = useCallback(() => {
    Promise.all([fetchTicketOptions(), coreRequest<{ id: string }>("/v1/users/me")])
      .then(([options, me]) => {
        setSelling({ ...options, mine: eventId === null || ownerId === me.id });
        setSellingFailed(false);
      })
      .catch(() => setSellingFailed(true));
  }, [eventId, ownerId]);

  // Again on return: payments are activated in another tab.
  useEffect(() => {
    loadSelling();
    window.addEventListener("focus", loadSelling);
    return () => window.removeEventListener("focus", loadSelling);
  }, [loadSelling]);

  const addsPhotos = values.media_urls.some(
    (url) => url.trim() && !media.some((item) => item.url === url.trim()),
  );
  const priced = Number(values.price || 0) > 0;
  const canSell = selling !== null && selling.open && selling.mine;
  const ticketError = useTicketError(ticketMode(values.tickets, priced));
  const statuses: readonly EventStatus[] = ORGANIZER_STATUSES.some((s) => s === initial.status)
    ? ORGANIZER_STATUSES
    : [...ORGANIZER_STATUSES, initial.status];
  const timeZones = zones.includes(values.timezone) ? zones : [values.timezone, ...zones];

  function set<K extends keyof FormValues>(key: K, value: FormValues[K]) {
    setValues((current) => ({ ...current, [key]: value }));
  }

  function field(name: string) {
    return {
      id: `${formId}-${name}`,
      "aria-invalid": errors[name] ? true : undefined,
      "aria-describedby": errors[name] ? `${formId}-${name}-error` : undefined,
    };
  }

  function fieldError(name: string) {
    return errors[name] ? (
      <p id={`${formId}-${name}-error`} className={styles.error}>
        {errors[name]}
      </p>
    ) : null;
  }

  const pin =
    values.latitude.trim() && values.longitude.trim()
      ? { lat: Number(values.latitude), lng: Number(values.longitude) }
      : null;
  const validPin = pin && Math.abs(pin.lat) <= 90 && Math.abs(pin.lng) <= 180 ? pin : null;

  function setPin(lat: number, lng: number) {
    setValues((current) => ({ ...current, latitude: lat.toFixed(6), longitude: lng.toFixed(6) }));
  }

  function clearLocationError() {
    setErrors((current) => ({ ...current, location: "", latitude: "", longitude: "" }));
  }

  function changeLocation(location: string) {
    clearLocationError();
    setValues((current) =>
      typedPin ? { ...current, location } : { ...current, location, latitude: "", longitude: "" },
    );
    setGeocode({ status: "idle" });
  }

  /** One end of an all-day event: its day, and the hour that is asked for without a suggestion. */
  function dayAndTime(name: "from_datetime" | "to_datetime", timeLabel: string) {
    const [day, time] = [values[name].slice(0, 10), values[name].slice(11)];
    return (
      <div className={styles.inline}>
        <input
          {...field(name)}
          type="date"
          className={styles.input}
          required
          min={name === "to_datetime" ? values.from_datetime.slice(0, 10) : undefined}
          value={day}
          onChange={(e) => {
            const next = e.target.value;
            if (!next) {
              return;
            }
            setValues((current) => ({
              ...current,
              [name]: `${next}T${current[name].slice(11)}`,
              ...(name === "from_datetime" && current.to_datetime.slice(0, 10) < next
                ? { to_datetime: `${next}T${current.to_datetime.slice(11)}` }
                : {}),
            }));
          }}
        />
        <input
          type="time"
          aria-label={timeLabel}
          className={styles.input}
          required={values.status === "published" || !values.is_all_day}
          value={time}
          onChange={(e) => set(name, `${day}T${e.target.value}`)}
        />
      </div>
    );
  }

  async function findOnMap() {
    const query = values.location.trim();
    if (!query) {
      return;
    }
    setGeocode({ status: "searching" });
    const result = await geocodePlace(query, locale);
    if (result.status === "found") {
      setPin(result.center.lat, result.center.lng);
      setTypedPin(false);
      clearLocationError();
      setGeocode({ status: "found", address: result.address });
    } else {
      setGeocode({ status: result.status });
    }
  }

  function goTo(next: number) {
    if (!touch) {
      return;
    }
    setStep(next);
    window.scrollTo(0, 0);
    stepRef.current?.focus({ preventScroll: true });
  }

  /** Shows what is missing on the first of these steps where something is. */
  function stepsComplete(steps: readonly number[]): boolean {
    for (const index of steps) {
      const fields = formRef.current?.querySelectorAll<HTMLInputElement>(
        `[data-step="${index}"] :is(input, select, textarea)`,
      );
      const missing = [...(fields ?? [])].find((input) => !input.checkValidity());
      if (missing) {
        flushSync(() => setStep(index));
        missing.reportValidity();
        return false;
      }
    }
    return true;
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (saving) {
      return;
    }
    if (touch && step < STEP_COUNT - 1) {
      if (stepsComplete([step])) {
        goTo(step + 1);
      }
      return;
    }
    if (!touch || stepsComplete([0, 1, 2, 3, 4])) {
      void save(values);
    }
  }

  function saveDraft() {
    // A draft may still lack how it is sold.
    if (stepsComplete([0, 1, 3])) {
      void save({ ...values, status: "draft" });
    }
  }

  async function save(values: FormValues) {
    setSaving(true);
    setErrors({});
    setFormError(null);
    try {
      const payload = toPayload(values, canSell);
      const saved = savedId
        ? await updateEvent(savedId, payload)
        : await createEvent(payload);
      if (payload.status === "published" && saved.status === "draft") {
        setSavedId(saved.id);
        setErrors({ location: t("form.addressNotFound") });
        goTo(FIELD_STEPS.location!);
        setFormError(t("form.savedAsDraft"));
        setSaving(false);
        return;
      }
      const waits = saved.media?.some((item) => item.status === "pending");
      // Sharing is offered once, when the event goes public; later from the list.
      const published =
        (eventId === null || initial.status !== "published") &&
        saved.status === "published" &&
        saved.has_page;
      const query = new URLSearchParams({
        ...(waits ? { photos: "waiting" } : {}),
        ...(published ? { share: saved.id } : {}),
      }).toString();
      router.push(returnHref === "/events" && query ? `/events?${query}` : returnHref);
    } catch (error) {
      if (error instanceof CoreApiError && error.errors.length > 0) {
        const byField: Record<string, string> = {};
        const other: string[] = [];
        for (const item of error.errors) {
          if (item.field && INLINE_ERROR_FIELDS.has(item.field)) {
            const known = CORE_ERRORS[item.message];
            byField[item.field] ??=
              ticketError(item.field, item.message) ??
              (known ? t(`form.${known}`) : item.message);
          } else {
            other.push(item.field ? `${item.field}: ${item.message}` : item.message);
          }
        }
        setErrors(byField);
        const steps = Object.keys(byField).map((name) => FIELD_STEPS[name] ?? 0);
        if (steps.length > 0) {
          goTo(Math.min(...steps));
        }
        setFormError(other.length > 0 ? other.join(" ") : t("form.fixErrors"));
      } else if (error instanceof CoreApiError && error.status === 401) {
        setFormError(t("errors.signIn"));
      } else {
        setFormError(t("errors.save"));
      }
      setSaving(false);
    }
  }

  const coordinates = (
    <>
          <div className={styles.field}>
            <label htmlFor={`${formId}-latitude`}>{t("form.latitude")}</label>
            <input
              {...field("latitude")}
              type="number"
              step="any"
              min={-90}
              max={90}
              className={styles.input}
              value={values.latitude}
              onChange={(e) => {
                setTypedPin(e.target.value.trim() !== "");
                set("latitude", e.target.value);
              }}
            />
            {fieldError("latitude")}
          </div>
          <div className={styles.field}>
            <label htmlFor={`${formId}-longitude`}>{t("form.longitude")}</label>
            <input
              {...field("longitude")}
              type="number"
              step="any"
              min={-180}
              max={180}
              className={styles.input}
              value={values.longitude}
              onChange={(e) => {
                setTypedPin(e.target.value.trim() !== "");
                set("longitude", e.target.value);
              }}
            />
            {fieldError("longitude")}
          </div>
    </>
  );

  return (
    <form ref={formRef} onSubmit={onSubmit} noValidate={touch} className={styles.form}>
      {touch && (
        <div className={styles.stepHead}>
          <div className={styles.stepBars} aria-hidden="true">
            {Array.from({ length: STEP_COUNT }, (_, index) => (
              <i key={index} data-done={index <= step} />
            ))}
          </div>
          <div className={styles.stepLine}>
            <p ref={stepRef} tabIndex={-1}>
              {t("form.step", { step: step + 1, total: STEP_COUNT })}
            </p>
            {eventId === null || initial.status === "draft" ? (
              <button type="button" disabled={saving} onClick={saveDraft}>
                {t("form.saveDraft")}
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={() => {
                  if (stepsComplete([0, 1, 2, 3, 4])) {
                    void save(values);
                  }
                }}
              >
                {t("form.saveNow")}
              </button>
            )}
          </div>
        </div>
      )}
      <section
        className={styles.section}
        data-step={0}
        hidden={touch && step !== 0}
        aria-labelledby={`${formId}-what`}
      >
        <h2 id={`${formId}-what`} className={styles.sectionTitle}>
          {t("form.sections.what")}
        </h2>
        <div className={styles.grid}>
          <div className={`${styles.field} ${styles.wide}`}>
            <label htmlFor={`${formId}-title`}>{t("form.title")}</label>
            <input
              {...field("title")}
              className={styles.input}
              required
              maxLength={255}
              value={values.title}
              onChange={(e) => set("title", e.target.value)}
            />
            {fieldError("title")}
          </div>
          <div className={`${styles.field} ${styles.wide}`}>
            <label htmlFor={`${formId}-description`}>{t("form.description")}</label>
            <textarea
              {...field("description")}
              className={styles.input}
              value={values.description}
              onChange={(e) => set("description", e.target.value)}
            />
            {fieldError("description")}
          </div>
          <div className={styles.field}>
            <label htmlFor={`${formId}-kind`}>{t("form.kind")}</label>
            <select
              {...field("kind")}
              className={styles.input}
              value={values.kind}
              onChange={(e) => set("kind", e.target.value as EventKind | "")}
            >
              <option value="">{t("form.kindNone")}</option>
              {EVENT_KINDS.map((kind) => (
                <option key={kind} value={kind}>
                  {tKinds(kind)}
                </option>
              ))}
            </select>
            {fieldError("kind")}
          </div>
          <div className={styles.field}>
            <label htmlFor={`${formId}-source_locale`}>{t("form.language")}</label>
            <select
              {...field("source_locale")}
              className={styles.input}
              value={values.source_locale}
              onChange={(e) => set("source_locale", e.target.value as AppLocale)}
            >
              {LOCALE_OPTIONS.map((option) => (
                <option key={option.code} value={option.code}>
                  {option.label}
                </option>
              ))}
            </select>
            {fieldError("source_locale")}
          </div>
          <div className={`${styles.field} ${styles.wide}`}>
            <label htmlFor={`${formId}-tags`}>{t("form.tags")}</label>
            <input
              {...field("tags")}
              className={styles.input}
              value={values.tags}
              onChange={(e) => set("tags", e.target.value)}
            />
            {fieldError("tags") ?? <p className={styles.hint}>{t("form.tagsHint")}</p>}
          </div>
        </div>
      </section>

      <section
        className={styles.section}
        data-step={1}
        hidden={touch && step !== 1}
        aria-labelledby={`${formId}-when`}
      >
        <h2 id={`${formId}-when`} className={styles.sectionTitle}>
          {t("form.sections.whenWhere")}
        </h2>
        <div className={styles.grid}>
          <div className={styles.field}>
            <label htmlFor={`${formId}-from_datetime`}>{t("form.from")}</label>
            {touch || values.is_all_day ? (
              dayAndTime("from_datetime", t("form.fromTime"))
            ) : (
              <input
                {...field("from_datetime")}
                type="datetime-local"
                className={styles.input}
                required
                value={values.from_datetime}
                onChange={(e) => set("from_datetime", e.target.value)}
              />
            )}
            {fieldError("from_datetime")}
          </div>
          <div className={styles.field}>
            <label htmlFor={`${formId}-to_datetime`}>{t("form.to")}</label>
            {touch || values.is_all_day ? (
              dayAndTime("to_datetime", t("form.toTime"))
            ) : (
              <input
                {...field("to_datetime")}
                type="datetime-local"
                className={styles.input}
                required
                value={values.to_datetime}
                onChange={(e) => set("to_datetime", e.target.value)}
              />
            )}
            {fieldError("to_datetime")}
          </div>
          <div className={styles.field}>
            <label htmlFor={`${formId}-timezone`}>{t("form.timezone")}</label>
            <select
              {...field("timezone")}
              className={styles.input}
              value={values.timezone}
              onChange={(e) => set("timezone", e.target.value)}
            >
              {timeZones.map((zone) => (
                <option key={zone} value={zone}>
                  {zone}
                </option>
              ))}
            </select>
            {fieldError("timezone")}
          </div>
          <div className={styles.field}>
            <label className={styles.check}>
              <input
                type="checkbox"
                checked={values.is_all_day}
                aria-describedby={`${formId}-allDayHint`}
                onChange={(e) => setValues(e.target.checked ? withoutHours : withHours)}
              />
              {t("form.allDay")}
            </label>
            <p id={`${formId}-allDayHint`} className={styles.hint}>
              {t("form.allDayHint")}
            </p>
          </div>
          <div className={`${styles.field} ${styles.wide}`}>
            <label htmlFor={`${formId}-location`}>{t("form.location")}</label>
            <div className={styles.inline}>
              <input
                {...field("location")}
                className={styles.input}
                value={values.location}
                onChange={(e) => changeLocation(e.target.value)}
                onBlur={() => {
                  if (touch && geocode.status === "idle" && !validPin) {
                    void findOnMap();
                  }
                }}
              />
              <button
                type="button"
                className={styles.button}
                disabled={geocode.status === "searching" || !values.location.trim()}
                onClick={() => void findOnMap()}
              >
                {geocode.status === "searching" ? t("form.finding") : t("form.findOnMap")}
              </button>
            </div>
            {fieldError("location")}
            <p
              className={
                geocode.status === "notFound" || geocode.status === "failed"
                  ? styles.error
                  : styles.hint
              }
              aria-live="polite"
            >
              {geocode.status === "idle" && !validPin && t("form.findHint")}
              {geocode.status === "found" && t("form.found", { place: geocode.address })}
              {geocode.status === "notFound" && t("form.notFound")}
              {geocode.status === "failed" && t("form.geocodeFailed")}
            </p>
          </div>
          {touch ? (
            <details
              className={styles.wide}
              open={!!errors.latitude || !!errors.longitude || undefined}
            >
              <summary className={styles.summary}>{t("form.coordinates")}</summary>
              <div className={styles.grid}>{coordinates}</div>
            </details>
          ) : (
            coordinates
          )}
          {validPin && (
            <div className={`${styles.field} ${styles.wide}`}>
              <PinMap position={validPin} label={t("form.pinLabel")} onMove={setPin} />
              <p className={styles.hint}>
                {t("form.pinHint")}{" "}
                <a
                  href={`https://www.openstreetmap.org/?mlat=${validPin.lat}&mlon=${validPin.lng}#map=17/${validPin.lat}/${validPin.lng}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t("form.viewOnMap")}
                </a>
              </p>
            </div>
          )}
        </div>
      </section>

      <section
        className={styles.section}
        data-step={2}
        hidden={touch && step !== 2}
        aria-labelledby={`${formId}-capacity`}
      >
        <h2 id={`${formId}-capacity`} className={styles.sectionTitle}>
          {t("form.sections.capacity")}
        </h2>
        <div className={styles.grid}>
          <div className={styles.field}>
            <label htmlFor={`${formId}-member_limit`}>{t("form.memberLimit")}</label>
            <input
              {...field("member_limit")}
              type="number"
              min={0}
              step={1}
              className={styles.input}
              value={values.member_limit}
              onChange={(e) => set("member_limit", e.target.value)}
            />
            {fieldError("member_limit") ?? (
              <p className={styles.hint}>{t("form.memberLimitHint")}</p>
            )}
          </div>
          <div className={styles.field}>
            <label htmlFor={`${formId}-price_cents`}>{t("form.price")}</label>
            <div className={styles.inline}>
              <input
                {...field("price_cents")}
                type="number"
                min={0}
                step={0.01}
                className={styles.input}
                value={values.price}
                onChange={(e) =>
                  setValues((current) => ({
                    ...current,
                    price: e.target.value,
                    free_entry: e.target.value.trim() !== "" && Number(e.target.value) === 0,
                  }))
                }
              />
              <input
                {...field("currency")}
                aria-label={t("form.currency")}
                className={`${styles.input} ${styles.currency}`}
                maxLength={3}
                value={values.currency}
                onChange={(e) => set("currency", e.target.value.toUpperCase())}
              />
            </div>
            {fieldError("price_cents") ?? fieldError("currency") ?? (
              <p className={styles.hint}>{t("form.priceHint")}</p>
            )}
          </div>
        </div>
        {canSell && (
          <TicketFields
            id={formId}
            values={values.tickets}
            priceCents={Math.round(Number(values.price || 0) * 100)}
            card={selling.card}
            mustChoose={priced && values.status === "published"}
            errors={errors}
            onChange={(tickets) => set("tickets", tickets)}
          />
        )}
        {selling?.open && !selling.mine && priced && (
          <p className={`${styles.hint} ${styles.spaced}`}>{t("form.tickets.notOwner")}</p>
        )}
        {selling === null && sellingFailed && (
          <p className={`${styles.error} ${styles.spaced}`} role="alert">
            {t("form.tickets.loadFailed")}{" "}
            <button type="button" className={styles.button} onClick={loadSelling}>
              {t("form.tickets.retry")}
            </button>
          </p>
        )}
      </section>

      <section
        className={styles.section}
        data-step={2}
        hidden={touch && step !== 2}
        aria-labelledby={`${formId}-perks`}
      >
        <h2 id={`${formId}-perks`} className={styles.sectionTitle}>
          {t("form.sections.perks")}
        </h2>
        <div className={styles.checks}>
          <label className={styles.check}>
            <input
              type="checkbox"
              disabled={priced}
              checked={!priced && values.free_entry}
              onChange={(e) => set("free_entry", e.target.checked)}
            />
            {t("form.freeEntry")}
          </label>
          <label className={styles.check}>
            <input
              type="checkbox"
              checked={values.free_food}
              onChange={(e) => set("free_food", e.target.checked)}
            />
            {t("form.freeFood")}
          </label>
          <label className={styles.check}>
            <input
              type="checkbox"
              checked={values.free_drink}
              onChange={(e) => set("free_drink", e.target.checked)}
            />
            {t("form.freeDrink")}
          </label>
        </div>
        {fieldError("free_entry")}
        {(values.free_food || values.free_drink) && (
          <div className={`${styles.field} ${styles.spaced}`}>
            <label htmlFor={`${formId}-free_offer`}>{t("form.freeOffer")}</label>
            <input
              {...field("free_offer")}
              className={styles.input}
              value={values.free_offer}
              onChange={(e) => set("free_offer", e.target.value)}
            />
            {fieldError("free_offer") ?? <p className={styles.hint}>{t("form.freeOfferHint")}</p>}
          </div>
        )}
      </section>

      <section
        className={styles.section}
        data-step={3}
        hidden={touch && step !== 3}
        aria-labelledby={`${formId}-photos`}
      >
        <h2 id={`${formId}-photos`} className={styles.sectionTitle}>
          {t("form.sections.photos")}
        </h2>
        <p className={styles.photosIntro}>{t("form.photos.intro")}</p>
        <ul className={styles.photosSteps}>
          <li>{t("form.photos.instagram")}</li>
          <li>{t("form.photos.single")}</li>
          <li>{t("form.photos.review")}</li>
        </ul>
        <div className={styles.grid}>
          {values.media_urls.map((url, index) => {
            const saved = media.find((item) => item.url === url);
            const id = `${formId}-media-${index}`;
            return (
              <div key={index} className={styles.field}>
                <label htmlFor={id}>{t("form.photos.link", { number: index + 1 })}</label>
                <input
                  id={id}
                  inputMode="url"
                  className={styles.input}
                  placeholder="https://www.instagram.com/p/…"
                  aria-invalid={errors.media_urls ? true : undefined}
                  aria-describedby={errors.media_urls ? `${formId}-media-error` : undefined}
                  value={url}
                  onChange={(e) => {
                    const next: [string, string] = [...values.media_urls];
                    next[index] = e.target.value;
                    set("media_urls", next);
                  }}
                />
                {looksPrivate(url) && (
                  <p className={styles.error}>{t("form.photos.private")}</p>
                )}
                {saved && (
                  <p className={saved.status === "rejected" ? styles.error : styles.hint}>
                    {t(`form.photos.status.${saved.status}`)}
                  </p>
                )}
              </div>
            );
          })}
        </div>
        {errors.media_urls && (
          <p id={`${formId}-media-error`} className={styles.error}>
            {t("form.photos.invalid")}
          </p>
        )}
        {addsPhotos && (
          <label className={`${styles.check} ${styles.spaced}`}>
            <input
              type="checkbox"
              required
              checked={values.media_rules_accepted}
              onChange={(e) => set("media_rules_accepted", e.target.checked)}
            />
            {t("form.photos.rules")}
          </label>
        )}
      </section>

      <section
        className={styles.section}
        data-step={4}
        hidden={touch && step !== 4}
        aria-labelledby={`${formId}-publish`}
      >
        <h2 id={`${formId}-publish`} className={styles.sectionTitle}>
          {t("form.sections.publish")}
        </h2>
        <fieldset className={`${styles.checks} ${styles.statusGroup}`}>
          <legend className={styles.label}>{t("form.statusLabel")}</legend>
          {statuses.map((status) => (
            <label key={status} className={styles.check}>
              <input
                type="radio"
                name={`${formId}-status`}
                value={status}
                checked={values.status === status}
                onChange={() => set("status", status)}
              />
              {t(`status.${status}`)}
            </label>
          ))}
        </fieldset>
        <label className={styles.check}>
          <input
            type="checkbox"
            checked={values.is_public}
            onChange={(e) => set("is_public", e.target.checked)}
          />
          {t("form.isPublic")}
        </label>
        {fieldError("status") ?? <p className={styles.hint}>{t("form.publishHint")}</p>}
      </section>

      {formError && (
        <p ref={showError} className={styles.banner} role="alert">
          {formError}
        </p>
      )}
      <div className={styles.footer}>
        {touch && step > 0 ? (
          <button
            type="button"
            className={styles.button}
            disabled={saving}
            onClick={() => goTo(step - 1)}
          >
            {t("form.previous")}
          </button>
        ) : (
          <Link href={returnHref} className={styles.button}>
            {t("form.cancel")}
          </Link>
        )}
        <button type="submit" className={`${styles.button} ${styles.primary}`} disabled={saving}>
          {saving
            ? t("form.saving")
            : touch && step < STEP_COUNT - 1
              ? t("form.next")
              : t("form.save")}
        </button>
      </div>
    </form>
  );
}
