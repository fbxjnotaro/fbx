import { coreRequest } from "@/lib/core-api";
import type {
  EventSource,
  EventStatus,
  MediaPlatform,
  MediaStatus,
  OrganizerEvent,
} from "@/lib/events/organizer-api";
import type { ReportReason } from "@/lib/event-page/api";

export type AdminEvent = OrganizerEvent & {
  owner_id: string;
  owner_email: string | null;
  source: EventSource;
};

export type AdminAccount = {
  id: string;
  email: string | null;
  display_name: string | null;
  role: "common" | "partner" | "admin";
  status: string;
  email_verified: boolean;
};

export type AdminBusiness = {
  id: string;
  title: string;
  email: string;
  owner_id: string;
  owner_email: string | null;
  is_verified: boolean;
};

export type AdminEventQuery = {
  source?: EventSource;
  status?: EventStatus;
  q?: string;
};

export function listAdminEvents(query: AdminEventQuery = {}): Promise<AdminEvent[]> {
  const params = new URLSearchParams();
  if (query.source) params.set("source", query.source);
  if (query.status) params.set("status", query.status);
  if (query.q) params.set("q", query.q);
  const suffix = params.size ? `?${params}` : "";
  return coreRequest(`/v1/admin/events${suffix}`);
}

export function listAdminUsers(q?: string): Promise<AdminAccount[]> {
  const suffix = q ? `?q=${encodeURIComponent(q)}` : "";
  return coreRequest(`/v1/admin/users${suffix}`);
}

export function listAdminTeam(): Promise<AdminAccount[]> {
  return coreRequest("/v1/admin/team");
}

export function listAdminBusinesses(): Promise<AdminBusiness[]> {
  return coreRequest("/v1/admin/businesses");
}

export type AdminMedia = {
  id: string;
  event_id: string;
  event_name: string;
  owner_email: string | null;
  platform: MediaPlatform;
  url: string;
  embed_url: string;
  status: MediaStatus;
};

export type AdminReport = {
  id: string;
  event_id: string;
  event_name: string;
  reason: ReportReason;
  message: string;
  created_at: string;
};

export function getModeration(): Promise<{ media: AdminMedia[]; reports: AdminReport[] }> {
  return coreRequest("/v1/admin/moderation");
}

export function decideMedia(id: string, status: "approved" | "rejected"): Promise<void> {
  return coreRequest(`/v1/admin/media/${encodeURIComponent(id)}`, {
    method: "POST",
    json: { status },
  });
}

export function settleReport(id: string): Promise<void> {
  return coreRequest(`/v1/admin/reports/${encodeURIComponent(id)}`, { method: "DELETE" });
}
