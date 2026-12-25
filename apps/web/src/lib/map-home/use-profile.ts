import { useEffect, useRef, useState } from "react";
import { CoreApiError } from "@/lib/core-api";
import { fetchProfile, updateProfile, type Profile } from "@/lib/profile-api";
import type { SearchArea } from "./types";

const LEGACY_PREFERENCES_KEY = "fbx.mapHome.preferences.v1";

export type ProfileState =
  | { status: "loading" }
  | { status: "ready"; profile: Profile }
  /** Guest preview, or Core could not answer. */
  | { status: "unavailable" };

export type AddressSaveResult = "saved" | "notFound" | "failed";

export function homeArea(state: ProfileState): SearchArea | null {
  if (state.status !== "ready") {
    return null;
  }
  const { location, location_latitude: lat, location_longitude: lng } = state.profile;
  return location && lat !== null && lng !== null
    ? { center: { lat, lng }, label: location, mode: "address" }
    : null;
}

export function useProfile(signedIn: boolean) {
  const [state, setState] = useState<ProfileState>(
    signedIn ? { status: "loading" } : { status: "unavailable" },
  );
  const [interestsFailed, setInterestsFailed] = useState(false);
  const savedInterests = useRef<string[]>([]);
  const latestInterestsSave = useRef(0);

  useEffect(() => {
    try {
      window.localStorage.removeItem(LEGACY_PREFERENCES_KEY);
    } catch {
      return;
    }
  }, []);

  useEffect(() => {
    if (!signedIn) {
      return;
    }
    let cancelled = false;
    fetchProfile().then(
      (profile) => {
        if (!cancelled) {
          savedInterests.current = profile.interests;
          setState({ status: "ready", profile });
        }
      },
      () => {
        if (!cancelled) {
          setState({ status: "unavailable" });
        }
      },
    );
    return () => {
      cancelled = true;
    };
  }, [signedIn]);

  function patchProfile(change: Partial<Profile>) {
    setState((current) =>
      current.status === "ready"
        ? { status: "ready", profile: { ...current.profile, ...change } }
        : current,
    );
  }

  async function saveInterests(interests: string[]) {
    const save = ++latestInterestsSave.current;
    setInterestsFailed(false);
    patchProfile({ interests });
    try {
      const profile = await updateProfile({ interests });
      savedInterests.current = profile.interests;
      if (save === latestInterestsSave.current) {
        patchProfile({ interests: profile.interests });
      }
    } catch {
      if (save === latestInterestsSave.current) {
        setInterestsFailed(true);
        patchProfile({ interests: savedInterests.current });
      }
    }
  }

  async function saveAddress(location: string): Promise<AddressSaveResult> {
    try {
      const profile = await updateProfile({ location });
      patchProfile({
        location: profile.location,
        location_latitude: profile.location_latitude,
        location_longitude: profile.location_longitude,
      });
      return "saved";
    } catch (error) {
      return error instanceof CoreApiError && error.status === 422 ? "notFound" : "failed";
    }
  }

  return { state, interestsFailed, saveInterests, saveAddress };
}
