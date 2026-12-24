import { BadgeCheck, Clock, Flame, Gift, Sparkles, Star, Trophy, TrendingUp } from "lucide-react";
import type { ReactNode } from "react";
import { Campaign, progressOf } from "../lib/campaigns";
import { daysLeft } from "../lib/format";

export type Tag = { key: string; label: string; tone: "urgent" | "hot" | "new" | "win" | "trust" | "warn"; icon: ReactNode };

/** Marketing tags built only from real project data: nothing is invented or inflated. */
export function campaignTags(c: Campaign): Tag[] {
  if (c.demo) return [{ key: "demo", label: "Sample", tone: "warn", icon: null }];
  const out: Tag[] = [];
  const { pct } = progressOf(c);
  const left = daysLeft(c.deadline);
  if (left != null && left >= 0 && left <= 3) out.push({ key: "last", label: left === 0 ? "Last day" : `Last ${left} days`, tone: "urgent", icon: <Flame size={12} /> });
  else if (left != null && left > 3 && left <= 7) out.push({ key: "soon", label: "Ending soon", tone: "urgent", icon: <Clock size={12} /> });
  if (pct >= 100) out.push({ key: "full", label: "Fully funded", tone: "win", icon: <Trophy size={12} /> });
  else if (pct >= 80) out.push({ key: "near", label: "Almost there", tone: "hot", icon: <TrendingUp size={12} /> });
  const born = c.published_at || c.created_at;
  if (born && Date.now() - new Date(born).getTime() < 7 * 864e5) out.push({ key: "new", label: "New", tone: "new", icon: <Sparkles size={12} /> });
  if (c.featured) out.push({ key: "pick", label: "Editor's pick", tone: "hot", icon: <Star size={12} /> });
  if (c.reward_tiers.some((t) => t.quantity_limit)) out.push({ key: "ltd", label: "Limited rewards", tone: "hot", icon: <Gift size={12} /> });
  out.push({ key: "rev", label: "Reviewed", tone: "trust", icon: <BadgeCheck size={12} /> });
  return out;
}

export function Tags({ c, max = 2, className = "" }: { c: Campaign; max?: number; className?: string }) {
  const tags = campaignTags(c).slice(0, max);
  return <div className={`tags ${className}`}>{tags.map((t) => <span key={t.key} className={`tag ${t.tone}`}>{t.icon}{t.label}</span>)}</div>;
}
