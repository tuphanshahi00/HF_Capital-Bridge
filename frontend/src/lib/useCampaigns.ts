import { ApiError } from "./api";
import { Campaign, listCampaigns, PREVIEW_CAMPAIGNS } from "./campaigns";
import { useLoad } from "./useLoad";

/** Loads public campaigns; if the API is unreachable (network error) falls back to clearly-labelled preview data. */
export function useCampaigns(params: Record<string, string> = {}) {
  const key = JSON.stringify(params);
  const state = useLoad<Campaign[]>(() => listCampaigns(params), [key]);
  const offline = state.error instanceof ApiError && state.error.status === 0;
  const campaigns = offline ? PREVIEW_CAMPAIGNS : state.data || [];
  return { ...state, campaigns, preview: offline, hardError: state.error && !offline ? state.error : null };
}
