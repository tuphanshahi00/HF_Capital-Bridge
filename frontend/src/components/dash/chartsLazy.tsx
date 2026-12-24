import { ComponentProps, lazy, Suspense } from "react";

/** Recharts is ~350 KB; load it only when a chart is actually on screen. */
const Area = lazy(() => import("./charts").then((m) => ({ default: m.AreaTrend })));
const Ring = lazy(() => import("./charts").then((m) => ({ default: m.Donut })));
const Hold = ({ h }: { h: number }) => <div className="chart-hold" style={{ height: h }} aria-hidden />;

export function AreaTrend(props: ComponentProps<typeof Area>) { return <Suspense fallback={<Hold h={240} />}><Area {...props} /></Suspense>; }
export function Donut(props: ComponentProps<typeof Ring>) { return <Suspense fallback={<Hold h={190} />}><Ring {...props} /></Suspense>; }
