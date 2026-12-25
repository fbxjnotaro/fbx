import { coreRequest } from "@/lib/core-api";

export type Profile = {
  interests: string[];
  location: string | null;
  location_latitude: number | null;
  location_longitude: number | null;
};

type UserMe = { profile: Profile | null };

const EMPTY_PROFILE: Profile = {
  interests: [],
  location: null,
  location_latitude: null,
  location_longitude: null,
};

export async function fetchProfile(): Promise<Profile> {
  return (await coreRequest<UserMe>("/v1/users/me")).profile ?? EMPTY_PROFILE;
}

/** Core geocodes `location` and answers 422, saving nothing, when it finds no coordinates. */
export async function updateProfile(
  patch: { interests: string[] } | { location: string },
): Promise<Profile> {
  const me = await coreRequest<UserMe>("/v1/users/me", { method: "PATCH", json: patch });
  return me.profile ?? EMPTY_PROFILE;
}
