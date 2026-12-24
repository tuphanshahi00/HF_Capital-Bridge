import { get } from "./api";
import { useLoad } from "./useLoad";

export type PlatformStats = { projects: number; supporters: number; raised_npr: string };

/** Public totals. Null while loading or if the API is unreachable, so the hero simply shows no numbers. */
export function usePlatformStats(): PlatformStats | null {
  const s = useLoad<PlatformStats>(() => get<PlatformStats>("/campaigns/stats/"), []);
  return s.data ?? null;
}
