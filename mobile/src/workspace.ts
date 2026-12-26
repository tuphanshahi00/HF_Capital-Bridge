/**
 * Pure workspace summaries shared by creator and backer dashboard views.
 * These are presentation helpers only; API permissions remain authoritative.
 */

export type ApiRows<T> = T[] | { results?: T[] | null } | null | undefined;

export type CreatorProjectStatus =
  | "draft"
  | "submitted"
  | "under_review"
  | "changes_requested"
  | "rejected"
  | "approved"
  | "published"
  | "active"
  | "paused"
  | "completed"
  | "expired"
  | "cancelled"
  | string;

export type WorkspaceContribution = {
  id: string;
  campaign_id: string;
  campaign_title: string;
  amount_npr?: string | number;
  amount?: string | number;
  currency: string;
  status: string;
  verified?: boolean;
  confirmed_at?: string | null;
  created_at: string;
  receipt_url?: string | null;
};

export function normalizeApiRows<T>(payload: ApiRows<T>): T[] {
  if (Array.isArray(payload)) return payload;
  if (payload && Array.isArray(payload.results)) return payload.results;
  return [];
}

export function summarizeCreatorProjects<T extends { status: CreatorProjectStatus }>(projects: T[]) {
  const statuses = projects.map((project) => String(project.status || "").toLowerCase());
  return {
    total: projects.length,
    live: statuses.filter((status) => status === "published" || status === "active").length,
    inReview: statuses.filter((status) => ["submitted", "under_review", "approved"].includes(status)).length,
    needsAttention: statuses.filter((status) => ["changes_requested", "rejected"].includes(status)).length,
    drafts: statuses.filter((status) => status === "draft").length,
  };
}

/** Only server-confirmed successful records count as completed contributions. */
export function confirmedContributionRows<T extends { verified?: boolean; status: string }>(rows: T[]): T[] {
  return rows.filter((row) => row.verified === true && row.status === "succeeded");
}

/** Pending intents are shown as in progress, never included in confirmed totals. */
export function pendingContributionRows<T extends { status: string }>(rows: T[]): T[] {
  return rows.filter((row) => row.status === "created" || row.status === "pending");
}

export function isPublicCampaignStatus(status: string): boolean {
  return ["published", "active", "completed", "expired"].includes(status);
}

export const MOBILE_WORKSPACE_DESTINATIONS = ["Home", "Explore", "Projects", "Updates", "Profile"] as const;
