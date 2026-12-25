import { Campaign, Media } from "./types";

export const npr = (n: number) => `NPR ${Math.round(n).toLocaleString("en-US")}`;
export const nprShort = (n: number) => (n >= 1e7 ? `NPR ${(n / 1e7).toFixed(1)} Cr` : n >= 1e5 ? `NPR ${(n / 1e5).toFixed(1)} L` : n >= 1e3 ? `NPR ${(n / 1e3).toFixed(1)}k` : `NPR ${Math.round(n)}`);
export const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, " ");
export function progressOf(c: Campaign) {
  const goal = Number(c.goal_amount) || 0;
  const raised = c.confirmed_amount_raised == null ? null : Number(c.confirmed_amount_raised);
  const pct = raised == null || goal <= 0 ? 0 : Math.min(100, Math.round((raised / goal) * 100));
  return { raised, goal, pct };
}
export const coverOf = (c: Campaign): Media | undefined => c.media?.find((m) => m.kind === "cover") || c.media?.[0];
export function daysLeft(deadline: string | null): string | null {
  if (!deadline) return null;
  const d = Math.ceil((new Date(deadline).getTime() - Date.now()) / 86400000);
  return Number.isNaN(d) ? null : d < 0 ? "Ended" : d === 0 ? "Last day" : `${d} day${d === 1 ? "" : "s"} left`;
}
export const timeAgo = (iso: string) => {
  const m = Math.floor((Date.now() - new Date(iso).getTime()) / 60000);
  return m < 1 ? "now" : m < 60 ? `${m}m` : m < 1440 ? `${Math.floor(m / 60)}h` : `${Math.floor(m / 1440)}d`;
};
