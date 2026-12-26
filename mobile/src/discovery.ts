export type CampaignSearchFilters = {
  q?: string;
  category?: string;
  country?: string;
  campaign_model?: string;
  sort?: "newest" | "ending_soon" | "goal" | string;
};

/** Build only the query parameters supported by the public Django campaign list. */
export function buildCampaignSearchPath(filters: CampaignSearchFilters): string {
  const params = new URLSearchParams();
  const values: Array<[string, string | undefined]> = [
    ["q", filters.q?.trim()],
    ["category", filters.category],
    ["country", filters.country],
    ["campaign_model", filters.campaign_model],
    ["sort", filters.sort || "newest"],
  ];

  for (const [key, value] of values) {
    if (value) params.set(key, value);
  }
  const query = params.toString();
  return `/campaigns/${query ? `?${query}` : ""}`;
}

export function campaignRows<T>(payload: T[] | { results?: T[] } | null | undefined): T[] {
  if (Array.isArray(payload)) return payload;
  if (payload && Array.isArray(payload.results)) return payload.results;
  return [];
}

export function countActiveCampaignFilters(filters: Pick<CampaignSearchFilters, "category" | "country" | "campaign_model">): number {
  return [filters.category, filters.country, filters.campaign_model].filter(Boolean).length;
}
