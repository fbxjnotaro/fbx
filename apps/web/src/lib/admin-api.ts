import { coreRequest } from "@/lib/core-api";
import type { EventSource, EventStatus, OrganizerEvent } from "@/lib/events/organizer-api";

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
