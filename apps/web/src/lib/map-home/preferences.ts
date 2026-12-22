import { useSyncExternalStore } from "react";
import {
  MAP_HOME_PREFERENCES_KEY,
  preferencesAllowed,
  readConsent,
  subscribeConsent,
} from "@/lib/cookie-consent";
import { EVENT_KINDS, type EventKind, type Preferences } from "./types";

export const DEFAULT_PREFERENCES: Preferences = { interests: [], prioritizePerks: false };

function parse(raw: string | null): Preferences {
  if (!raw) {
    return DEFAULT_PREFERENCES;
  }
  try {
    const value = JSON.parse(raw) as Partial<Record<keyof Preferences, unknown>>;
    const interests = Array.isArray(value.interests)
      ? value.interests.filter((kind): kind is EventKind =>
          EVENT_KINDS.includes(kind as EventKind),
        )
      : [];
    return { interests, prioritizePerks: value.prioritizePerks === true };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

let cache: { raw: string | null; value: Preferences } = {
  raw: null,
  value: DEFAULT_PREFERENCES,
};

function readSnapshot(): Preferences {
  if (!preferencesAllowed()) {
    dropStoredPreferencesIfRejected();
    cache = { raw: null, value: DEFAULT_PREFERENCES };
    return DEFAULT_PREFERENCES;
  }
  const raw = window.localStorage.getItem(MAP_HOME_PREFERENCES_KEY);
  if (raw !== cache.raw) {
    cache = { raw, value: parse(raw) };
  }
  return cache.value;
}

const listeners = new Set<() => void>();

function dropStoredPreferencesIfRejected(): void {
  if (preferencesAllowed()) {
    return;
  }
  try {
    if (window.localStorage.getItem(MAP_HOME_PREFERENCES_KEY) !== null) {
      window.localStorage.removeItem(MAP_HOME_PREFERENCES_KEY);
      cache = { raw: null, value: DEFAULT_PREFERENCES };
    }
  } catch {
    return;
  }
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  const onChange = () => {
    dropStoredPreferencesIfRejected();
    listener();
  };
  window.addEventListener("storage", onChange);
  const unsubscribeConsent = subscribeConsent(onChange);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onChange);
    unsubscribeConsent();
  };
}

export function savePreferences(preferences: Preferences): void {
  if (!preferencesAllowed()) {
    return;
  }
  window.localStorage.setItem(MAP_HOME_PREFERENCES_KEY, JSON.stringify(preferences));
  listeners.forEach((listener) => listener());
}

export function usePreferences(): Preferences {
  return useSyncExternalStore(subscribe, readSnapshot, () => DEFAULT_PREFERENCES);
}
