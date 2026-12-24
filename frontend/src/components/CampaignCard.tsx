import { MapPin } from "lucide-react";
import { Campaign, coverOf, progressOf } from "../lib/campaigns";
import { daysLeft, npr } from "../lib/format";
import { Link } from "../lib/router";
import { mediaUrl } from "../lib/api";
import { Tags } from "./Tags";

export function ProgressRing({ pct, size = 64, stroke = 5, label = true }: { pct: number; size?: number; stroke?: number; label?: boolean }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return (
    <svg className="ring" width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${pct}% funded`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--bg-3)" strokeWidth={stroke} />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--teal-bright)" strokeWidth={stroke} strokeLinecap="round"
        strokeDasharray={c} strokeDashoffset={c - (c * pct) / 100} transform={`rotate(-90 ${size / 2} ${size / 2})`} style={{ transition: "stroke-dashoffset 1.4s var(--ease)" }} />
      {label && <text x="50%" y="50%" textAnchor="middle" dominantBaseline="central" fill="var(--text)" fontFamily="var(--font-body)" fontSize={size * 0.26} fontWeight="600">{pct}%</text>}
    </svg>
  );
}

const TINTS: Array<[string, string, string]> = [["#e7f2ec", "#141715", "#9cc7b1"], ["#e7f2ec", "#1e4d3b", "#85c8ad"], ["#e7f2ec", "#4b8366", "#9cc7b1"], ["#f0f6f2", "#163a2c", "#80c6aa"]];
/** Flat category-tinted placeholder for campaigns without a photo. */
export function CoverArt({ seed, className }: { seed: string; className?: string }) {
  let h = 0;
  for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
  const [bg, fg, mid] = TINTS[h % TINTS.length];
  const x = 120 + (h % 220);
  return (
    <svg className={className} viewBox="0 0 600 340" preserveAspectRatio="xMidYMid slice" aria-hidden>
      <rect width="600" height="340" fill={bg} />
      <circle cx={x} cy="96" r="34" fill={mid} opacity=".55" />
      <path d={`M0 340 V230 L${120 + (h % 60)} 160 L260 240 L${380 + (h % 40)} 140 L520 230 L600 190 V340Z`} fill={mid} />
      <path d={`M0 340 V280 Q150 220 300 270 T600 250 V340Z`} fill={fg} />
    </svg>
  );
}

export function CampaignCard({ c, variant = "grid" }: { c: Campaign; variant?: "grid" | "wide" | "feature" | "compact" }) {
  const { pct, raised, goal } = progressOf(c);
  const cover = coverOf(c);
  const left = daysLeft(c.deadline);
  return (
    <article className={`ccard ${variant}`}>
      <Link to={`/campaign/${c.slug}`} className="ccard-link">
        <div className="ccard-media">
          {cover ? <img src={mediaUrl(cover.file_url)} alt={cover.alt_text || ""} loading="lazy" /> : <CoverArt seed={c.category + c.slug} />}
          <Tags c={c} max={variant === "compact" ? 1 : 2} className="ccard-tags" />
        </div>
        <div className="ccard-bar"><i style={{ width: `${pct}%` }} /></div>
        <div className="ccard-body">
          <h3>{c.title}</h3>
          {variant !== "compact" && <p>{c.short_description}</p>}
          <div className="ccard-stats">
            <b>{pct}% funded</b>
            {(c.confirmed_supporter_count ?? 0) > 0 && <span>{c.confirmed_supporter_count} backers</span>}
            {left != null && <span className={left <= 7 ? "urgent" : ""}>{left} days left</span>}
          </div>
          <div className="ccard-meta"><span className="cat">{c.category}</span><span><MapPin size={13} /> {c.location || "Nepal"}</span>{raised != null && variant === "feature" && <span>{npr(raised, true)} of {npr(goal, true)}</span>}</div>
        </div>
      </Link>
    </article>
  );
}

export function CardSkeletons({ n = 6 }: { n?: number }) {
  return <>{Array.from({ length: n }, (_, i) => <div key={i} className="skeleton" style={{ height: 340 }} />)}</>;
}
