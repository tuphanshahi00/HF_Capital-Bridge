import { Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { nprShort } from "../../lib/format";
import { Pill } from "./ui";

export const SERIES = ["#1E4D3B", "#4B8366", "#8DB8A2", "#C4DACD", "#E3E7E3"];

type Pt = { label: string; value: number };

function SalesTip({ active, payload, label, unit }: { active?: boolean; payload?: Array<{ value: number }>; label?: string; unit: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-xl border border-line bg-white px-3 py-2 text-xs">
      <div className="mb-1 text-mute">{label}</div>
      <div className="flex items-center gap-2"><b className="tabular-nums text-ink">{unit}: {nprShort(payload[0].value)}</b><Pill>{payload[0].value > 0 ? "received" : "none"}</Pill></div>
    </div>
  );
}

/** Smooth area chart: forest stroke, soft vertical fill, dashed grid. */
export function AreaTrend({ data, unit, height = 240 }: { data: Pt[]; unit: string; height?: number }) {
  return (
    <div style={{ height }}>
      <p className="sr-only">{unit} by month: {data.map((d) => `${d.label} ${d.value}`).join(", ")}</p>
      <div aria-hidden="true" style={{ height: "100%" }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart accessibilityLayer={false} data={data} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
          <defs><linearGradient id="cbArea" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#4B8366" stopOpacity={0.28} /><stop offset="100%" stopColor="#4B8366" stopOpacity={0.02} /></linearGradient></defs>
          <CartesianGrid strokeDasharray="4 6" vertical={false} stroke="#E3E7E3" />
          <XAxis dataKey="label" tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: "#5C645F" }} />
          <YAxis tickLine={false} axisLine={false} width={64} tick={{ fontSize: 12, fill: "#5C645F" }} tickFormatter={(v: number) => (v === 0 ? "0" : nprShort(v).replace("NPR ", ""))} allowDecimals={false} domain={[0, (m: number) => (m > 0 ? m : 100000)]} />
          <Tooltip content={<SalesTip unit={unit} />} cursor={{ stroke: "#1E4D3B", strokeDasharray: "3 4", strokeOpacity: 0.4 }} />
          <Area type="monotone" dataKey="value" stroke="#1E4D3B" strokeWidth={2.2} fill="url(#cbArea)" dot={false} activeDot={{ r: 5, fill: "#1E4D3B", stroke: "#fff", strokeWidth: 2 }} animationDuration={900} />
        </AreaChart>
      </ResponsiveContainer>
      </div>
    </div>
  );
}

/** Ring chart with a compact legend of pills. */
export function Donut({ data, total, centre }: { data: Pt[]; total: number; centre: string }) {
  const live = data.filter((d) => d.value > 0);
  return (
    <div>
      <div className="relative mx-auto h-[170px] w-[170px]">
        <p className="sr-only">{centre}: {live.map((d) => `${d.label} ${d.value}`).join(", ") || "none"}</p>
        <div aria-hidden="true" style={{ height: "100%" }}><ResponsiveContainer width="100%" height="100%">
          <PieChart accessibilityLayer={false}>
            <Pie rootTabIndex={-1} data={live.length ? live : [{ label: "none", value: 1 }]} dataKey="value" innerRadius={58} outerRadius={82} paddingAngle={live.length > 1 ? 3 : 0} cornerRadius={6} stroke="none" startAngle={90} endAngle={-270} animationDuration={900}>
              {(live.length ? live : [{ label: "none", value: 1 }]).map((d, i) => <Cell key={d.label} fill={live.length ? SERIES[i % SERIES.length] : "#E9ECE9"} />)}
            </Pie>
          </PieChart>
        </ResponsiveContainer></div>
        <div className="pointer-events-none absolute inset-0 grid place-content-center text-center"><b className="text-2xl font-bold tabular-nums text-ink">{total}</b><span className="text-xs text-mute">{centre}</span></div>
      </div>
      <ul className="m-0 mt-4 flex list-none flex-wrap justify-center gap-1.5 p-0">
        {live.map((d, i) => <li key={d.label} className="inline-flex items-center gap-1.5 rounded-full border border-line px-2.5 py-1 text-xs text-ink"><i className="h-2 w-2 rounded-full" style={{ background: SERIES[i % SERIES.length] }} />{d.label} <b className="tabular-nums">{d.value}</b></li>)}
      </ul>
    </div>
  );
}
