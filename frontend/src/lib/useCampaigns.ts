import { Campaign, listCampaigns } from "./campaigns";
import { useLoad } from "./useLoad";

/** Loads public campaigns. Errors are shown as errors, never replaced by sample data. */
export function useCampaigns(params: Record<string, string> = {}) {
  const key = JSON.stringify(params);
  const state = useLoad<Campaign[]>(() => listCampaigns(params), [key]);
  return { ...state, campaigns: state.data || [], preview: false, hardError: state.error };
}
