import { parseEventPage, type EventPage } from "./api";

const coreUrl = (process.env.API_INTERNAL_URL ?? "http://localhost:8000").replace(/\/$/, "");
const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

/**
 * Server side. Null when there is no such public event. With the visitor's cookies Core also
 * tells fbx Plus members what is free; without them it answers as to anyone.
 */
export async function loadEventPage(id: string, cookie?: string | null): Promise<EventPage | null> {
  if (!UUID.test(id)) {
    return null;
  }
  const response = await fetch(`${coreUrl}/v1/events/${id}/page`, {
    cache: "no-store",
    headers: cookie ? { cookie } : {},
  });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Core event page responded ${response.status}`);
  }
  return parseEventPage(await response.json());
}
