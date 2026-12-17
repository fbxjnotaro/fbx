import { useSyncExternalStore } from "react";
import { EVENT_KINDS, type EventKind, type Preferences } from "./types";

const STORAGE_KEY = "fbx.mapHome.preferences.v1";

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
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (raw !== cache.raw) {
    cache = { raw, value: parse(raw) };
  }
  return cache.value;
}

const listeners = new Set<() => void>();

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

export function savePreferences(preferences: Preferences): void {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences));
  listeners.forEach((listener) => listener());
}

export function usePreferences(): Preferences {
  return useSyncExternalStore(subscribe, readSnapshot, () => DEFAULT_PREFERENCES);
}
