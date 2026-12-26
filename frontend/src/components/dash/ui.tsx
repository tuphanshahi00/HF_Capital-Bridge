import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "../../lib/router";

export const EASE = [0.22, 1, 0.36, 1] as const;

/** White surface with a hairline border. Interactive cards lift 2px on hover. */
export function Card({ children, className = "", to, lift = false }: { children: ReactNode; className?: string; to?: string; lift?: boolean }) {
  const base = `rounded-[20px] border border-line bg-white p-5 ${className}`;
  if (to) return <Link to={to} className={`block no-underline text-inherit transition-transform duration-200 ease-out hover:-translate-y-0.5 ${base}`}>{children}</Link>;
  return lift ? <div className={`transition-transform duration-200 ease-out hover:-translate-y-0.5 ${base}`}>{children}</div> : <div className={base}>{children}</div>;
}

export function CardHead({ title, hint, right }: { title: string; hint?: string; right?: ReactNode }) {
  return (
    <div className="mb-4 flex items-start justify-between gap-3">
      <div><h3 className="m-0 text-base font-bold text-ink" style={{ fontFamily: "var(--font-display)" }}>{title}</h3>{hint && <p className="m-0 mt-0.5 text-xs text-mute">{hint}</p>}</div>
      {right}
    </div>
  );
}

/** Small tinted pill, for positive deltas and statuses. */
export function Pill({ children, tone = "good" }: { children: ReactNode; tone?: "good" | "warn" | "bad" | "plain" }) {
  const c = tone === "good" ? "bg-mint text-forest" : tone === "warn" ? "bg-[#F6EFE2] text-[#7A5A1E]" : tone === "bad" ? "bg-[#FBE9E6] text-[#B3402F]" : "bg-canvas text-mute";
  return <span className={`inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold tabular-nums ${c}`}>{children}</span>;
}

export function Kpi({ label, value, note, Icon, to, delta, tourId }: { label: string; value: ReactNode; note?: ReactNode; Icon: LucideIcon; to?: string; delta?: ReactNode; tourId?: string }) {
  const inner = (
    <>
      <div className="flex items-start justify-between">
        <span className="text-sm font-medium text-mute">{label}</span>
        <span className="grid h-9 w-9 place-items-center rounded-full bg-mint text-forest"><Icon size={16} /></span>
      </div>
      <div className="mt-3 flex items-end gap-2.5">
        <b className="text-[32px] font-bold leading-none tracking-tight tabular-nums text-ink" style={{ fontFamily: "var(--font-display)" }}>{value}</b>
        {delta}
      </div>
      {note && <p className="m-0 mt-2 text-xs text-mute">{note}</p>}
    </>
  );
  return <Card to={to} lift={!to} className="min-w-0">{inner}</Card>;
}

export function Bar({ pct, tone = "forest" }: { pct: number; tone?: "forest" | "sage" | "amber" | "mute" }) {
  const c = tone === "forest" ? "bg-forest" : tone === "sage" ? "bg-sage" : tone === "amber" ? "bg-[#C28A2B]" : "bg-[#BFC4C0]";
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-canvas" role="progressbar" aria-label="Progress" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}>
      <motion.div className={`h-full w-full origin-left rounded-full ${c}`} initial={{ scaleX: 0 }} animate={{ scaleX: Math.max(0, Math.min(100, pct)) / 100 }} transition={{ duration: 0.5, ease: EASE }} />
    </div>
  );
}

/** Row of compact metric columns with a thin bar under each. */
export function SummaryStrip({ items }: { items: Array<{ label: string; value: number; of?: number; tone?: "forest" | "sage" | "amber" | "mute" }> }) {
  return (
    <div className="grid grid-cols-2 gap-px overflow-hidden rounded-[20px] border border-line bg-line sm:grid-cols-3 lg:grid-cols-5" data-tour="kpis">
      {items.map((m) => (
        <div key={m.label} className="bg-white p-4">
          <span className="text-xs font-medium text-mute">{m.label}</span>
          <b className="mb-2.5 mt-1 block text-2xl font-bold tabular-nums text-ink" style={{ fontFamily: "var(--font-display)" }}>{m.value}</b>
          <Bar pct={m.of ? (m.value / m.of) * 100 : m.value ? 100 : 0} tone={m.tone} />
        </div>
      ))}
    </div>
  );
}

export function Stagger({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <motion.div className={className} initial="hidden" animate="show" transition={{ staggerChildren: 0.03 }}>{children}</motion.div>;
}
export const rise = { hidden: { opacity: 0, y: 14 }, show: { opacity: 1, y: 0, transition: { duration: 0.25, ease: EASE } } };
