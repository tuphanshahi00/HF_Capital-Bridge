export function npr(value: number | string | null | undefined, compact = false): string {
  const n = Number(value ?? 0);
  if (!Number.isFinite(n)) return "NPR 0";
  if (compact && Math.abs(n) >= 100000) {
    return `NPR ${new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 }).format(n)}`;
  }
  return `NPR ${new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(n)}`;
}

export function dateLabel(value?: string | null): string {
  if (!value) return "";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

export function daysLeft(deadline?: string | null): number | null {
  if (!deadline) return null;
  const ms = new Date(`${deadline}T23:59:59`).getTime() - Date.now();
  return Number.isNaN(ms) ? null : Math.max(0, Math.ceil(ms / 86400000));
}

export function relative(value?: string | null): string {
  if (!value) return "";
  const diff = Date.now() - new Date(value).getTime();
  const m = Math.round(diff / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} h ago`;
  const d = Math.round(h / 24);
  return d < 30 ? `${d} d ago` : dateLabel(value);
}

export function slugify(text: string): string {
  return text.toLowerCase().normalize("NFKD").replace(/[^\w\s-]/g, "").trim().replace(/[\s_]+/g, "-").replace(/-+/g, "-").slice(0, 80).replace(/^-|-$/g, "");
}

export const clamp = (n: number, min: number, max: number) => Math.min(max, Math.max(min, n));

/** Short rupee amount in the Nepali way: lakh (1,00,000) and crore (1,00,00,000). "रु" and Devanagari digits when lang is "ne". */
export function nprShort(value: number | string | null | undefined, lang: "en" | "ne" = "en"): string {
  const n = Number(value ?? 0);
  const v = Number.isFinite(n) ? Math.max(0, n) : 0;
  const cur = lang === "ne" ? "रु" : "NPR";
  const dig = (s: string) => (lang === "ne" ? s.replace(/\d/g, (d) => "०१२३४५६७८९"[Number(d)]) : s);
  const one = (x: number) => dig(String(Math.round(x * 10) / 10));
  if (v >= 1e7) return `${cur} ${one(v / 1e7)} ${lang === "ne" ? "करोड" : "crore"}`;
  if (v >= 1e5) return `${cur} ${one(v / 1e5)} ${lang === "ne" ? "लाख" : "lakh"}`;
  return `${cur} ${dig(new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(v))}`;
}
