import { get } from "./api";

export type Media = { id: string; kind: "cover" | "gallery" | "video"; alt_text: string; file_url: string; mime_type: string };
export type Tier = { id: string; title: string; description: string; amount: string; quantity_limit: number | null; estimated_delivery: string; requires_shipping: boolean; is_active?: boolean; add_ons?: { id?: string; title: string; description?: string; amount: string }[] };
export type Campaign = {
  id: string; slug: string; title: string; short_description: string; story: string; category: string; country: string; location: string;
  beneficiary_name: string; goal_amount: string; currency: string; deadline: string | null; status: string; campaign_model: string;
  creator?: string; creator_name: string; payment_eligibility: string; featured: boolean; published_at: string | null; created_at: string;
  confirmed_amount_raised: string | null; confirmed_supporter_count: number | null;
  budget_items: { id: string; label: string; amount: string; details: string }[];
  milestones: { id: string; title: string; due_date: string | null; description: string }[];
  faqs: { id: string; question: string; answer: string }[];
  reward_tiers: Tier[]; media: Media[];
  demo?: boolean;
};
export type CampaignUpdate = { id: string; title: string; body: string; is_public: boolean; created_at: string };

export const CATEGORIES = ["education", "health", "community", "environment", "livelihood", "arts", "emergency", "technology"] as const;

// Share identical public-list requests across homepage sections and short navigations.
// A short TTL avoids refetching the same list three times during one page render,
// while keeping public campaign data reasonably fresh.
const campaignListCache = new Map<string, { expiresAt: number; data: Campaign[] }>();
const campaignListInFlight = new Map<string, Promise<Campaign[]>>();
const CAMPAIGN_LIST_TTL_MS = 15_000;

export const listCampaigns = (params: Record<string, string> = {}) => {
  const normalized = { ...params };
  if (normalized.sort === "newest") delete normalized.sort; // API default is newest.
  const q = new URLSearchParams(Object.entries(normalized).filter(([, v]) => v).sort(([a], [b]) => a.localeCompare(b)));
  const path = `/campaigns/${q.toString() ? `?${q}` : ""}`;
  const cached = campaignListCache.get(path);
  if (cached && cached.expiresAt > Date.now()) return Promise.resolve(cached.data);
  const pending = campaignListInFlight.get(path);
  if (pending) return pending;
  const request = get<Campaign[]>(path).then((data) => {
    campaignListCache.set(path, { data, expiresAt: Date.now() + CAMPAIGN_LIST_TTL_MS });
    return data;
  }).finally(() => campaignListInFlight.delete(path));
  campaignListInFlight.set(path, request);
  return request;
};

/** Clear the short-lived public list cache after a successful campaign mutation. */
export function invalidateCampaignListCache() {
  campaignListCache.clear();
}
export const getCampaign = (slug: string) => get<Campaign>(`/campaigns/${encodeURIComponent(slug)}/`);
export const getUpdates = (slug: string) => get<CampaignUpdate[]>(`/campaigns/${encodeURIComponent(slug)}/updates/`);

/** Funding progress; null when the API does not disclose confirmed totals. */
export function progressOf(c: Campaign): { raised: number | null; goal: number; pct: number } {
  const goal = Number(c.goal_amount) || 0;
  const raised = c.confirmed_amount_raised == null ? null : Number(c.confirmed_amount_raised);
  const pct = raised == null || goal <= 0 ? 0 : Math.min(100, Math.round((raised / goal) * 100));
  return { raised, goal, pct };
}

export const coverOf = (c: Campaign): Media | undefined => c.media?.find((m) => m.kind === "cover") || c.media?.[0];

const demo = (i: number, o: Partial<Campaign>): Campaign => ({
  id: `demo-${i}`, slug: `demo-${i}`, story: "", country: "NP", location: "Nepal", beneficiary_name: "", currency: "NPR", deadline: null,
  status: "active", campaign_model: "donation", creator_name: "Capital Bridge preview", payment_eligibility: "disabled", featured: i === 1,
  published_at: null, created_at: new Date().toISOString(), confirmed_amount_raised: "0", confirmed_supporter_count: 0,
  budget_items: [], milestones: [], faqs: [], reward_tiers: [], media: [], demo: true, title: "", short_description: "", category: "community",
  goal_amount: "100000", ...o,
});

/** Shown only while the API is unreachable, and always labelled as preview data. */
export const PREVIEW_CAMPAIGNS: Campaign[] = [
  demo(1, { title: "A reading room for Bhaktapur's children", short_description: "Shelves, lamps and a librarian for a ward with no public library.", category: "education", location: "Bhaktapur", goal_amount: "450000" }),
  demo(2, { title: "Solar pumps for terraced farms in Dolakha", short_description: "Twelve households, one shared irrigation line, two dry seasons fewer.", category: "livelihood", location: "Dolakha", goal_amount: "820000" }),
  demo(3, { title: "Mobile eye-care camp for Karnali", short_description: "Screening and low-cost glasses for villages three days from a clinic.", category: "health", location: "Jumla", goal_amount: "300000" }),
  demo(4, { title: "Rebuilding the Gorkha village water tank", short_description: "Fixing the cracked tank that serves 90 families.", category: "emergency", location: "Gorkha", goal_amount: "260000" }),
  demo(5, { title: "Open-source maker lab in Pokhara", short_description: "Tools, a 3D printer and weekend classes for teenagers.", category: "technology", location: "Pokhara", goal_amount: "600000" }),
  demo(6, { title: "Folk-music archive of the Tamang valley", short_description: "Recording and preserving songs before the last singers are gone.", category: "arts", location: "Rasuwa", goal_amount: "180000" }),
];
