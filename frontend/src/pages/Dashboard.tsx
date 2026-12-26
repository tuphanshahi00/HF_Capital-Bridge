import { ArrowRight, Bell, Check, CheckCheck, Compass, HelpCircle, Heart, Lightbulb, LayoutDashboard, MessageSquare, Package, Plus, Receipt, Search, Settings, Wallet } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { PageSkeleton } from "../components/Skeleton";
import { Messages } from "../components/Messages";
import { Settings as SettingsPage } from "../components/Settings";
import { AppShell, ShellNav } from "../components/AppShell";
import { WelcomeSplash } from "../components/WelcomeSplash";
import { Counter } from "../motion/primitives";
import { takeWelcome } from "../lib/welcome";
import { useToast } from "../components/Toast";
import { del, get, mediaUrl, patch, post } from "../lib/api";
import { Campaign, coverOf, progressOf } from "../lib/campaigns";
import { NewProject, ProjectEditor } from "../components/dash/ProjectEditor";
import { AreaTrend, Donut } from "../components/dash/chartsLazy";
import { Bar, Card, CardHead, Kpi, Pill, Stagger, SummaryStrip, rise } from "../components/dash/ui";
import { motion } from "framer-motion";
import { dateLabel, npr, nprShort, relative } from "../lib/format";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";

type Follow = { id: string; campaign_id?: string; campaign_slug: string; campaign_title: string; category: string; status: string };
type Note = { id: string; title: string; message: string; target_path: string; read_at: string | null; created_at: string };
type Contribution = { id: string; campaign_title: string; amount_npr: string; status: string; created_at: string; receipt_url?: string | null };
type Order = { id: string; order_reference: string; campaign_title: string; reward_title: string; amount: string; quantity: number; fulfilment_status: string; tracking_number?: string; carrier?: string; created_at: string };
type PayOptions = { checkout_enabled: boolean; message?: string };
const rows = <T,>(r: T[] | { results?: T[] }) => (Array.isArray(r) ? r : r.results || []);
const STATUS_TONE = (s: string) => (["published", "active", "approved", "succeeded", "delivered", "completed"].includes(s) ? "ok" : ["rejected", "failed", "cancelled", "suspended"].includes(s) ? "bad" : ["draft", "changes_requested", "pending", "created"].includes(s) ? "warn" : "info");

export const NAV: ShellNav = [
  ["overview", "Overview", LayoutDashboard], ["ideas", "My projects", Lightbulb], ["messages", "Messages", MessageSquare], ["backing", "Backing", Receipt],
  ["preorders", "Pre-orders", Package], ["following", "Following", Heart], ["notifications", "Notifications", Bell], ["settings", "Settings", Settings],
];

export function PanelShell({ title, subtitle, heading, nav, current, base, children, actions }: { title: string; subtitle?: string; heading?: string; nav: ShellNav; current: string; base: string; children: ReactNode; actions?: ReactNode }) {
  return <AppShell area="admin" title={title} nav={nav} current={current} base={base} subtitle={subtitle} heading={heading} actions={actions}>{children}</AppShell>;
}

const LIVE = ["approved", "published", "active"], REVIEW = ["submitted", "under_review", "changes_requested"];
const tone = (s: string) => (STATUS_TONE(s) === "ok" ? "good" : STATUS_TONE(s) === "bad" ? "bad" : STATUS_TONE(s) === "warn" ? "warn" : "plain") as "good" | "bad" | "warn" | "plain";
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
function monthly(list: Contribution[]) {
  const now = new Date(), out: Array<{ label: string; value: number; k: string }> = [];
  for (let i = 5; i >= 0; i--) { const d = new Date(now.getFullYear(), now.getMonth() - i, 1); out.push({ label: MONTHS[d.getMonth()], value: 0, k: `${d.getFullYear()}-${d.getMonth()}` }); }
  for (const c of list) { if (c.status !== "succeeded") continue; const d = new Date(c.created_at), m = out.find((x) => x.k === `${d.getFullYear()}-${d.getMonth()}`); if (m) m.value += Number(c.amount_npr) || 0; }
  return out;
}
const HEADINGS: Record<string, [string, string]> = {
  messages: ["Messages", "Talk with innovators and investors"],
  ideas: ["My projects", "Where your projects stand"], backing: ["Backing", "Everything you have contributed"], preorders: ["Pre-orders", "Your orders and their delivery status"],
  following: ["Following", "Projects you are keeping up with"], notifications: ["Notifications", "Updates from projects you follow"], settings: ["Settings", "Profile, security and preferences"],
};

function Thumb({ c }: { c: Campaign }) {
  const m = coverOf(c);
  return <span className="grid h-16 w-16 shrink-0 place-items-center overflow-hidden rounded-2xl bg-mint text-forest">{m ? <img src={mediaUrl(m.file_url)} alt="" className="h-full w-full object-cover" loading="lazy" /> : <Lightbulb size={20} />}</span>;
}

function ProjectCard({ c }: { c: Campaign }) {
  const { raised, goal, pct } = progressOf(c);
  return (
    <motion.div variants={rise}>
      <Card to={`/dashboard/ideas/${c.slug}`} className="h-full">
        <div className="flex gap-4">
          <Thumb c={c} />
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2"><b className="line-clamp-2 text-[15px] leading-snug text-ink">{c.title}</b><Pill tone={tone(c.status)}>{c.status.replace(/_/g, " ")}</Pill></div>
            <p className="m-0 mt-1 text-xs capitalize text-mute">{c.category || "Uncategorised"}{c.location ? ` · ${c.location}` : ""}</p>
          </div>
        </div>
        <div className="mt-4 flex items-baseline justify-between text-xs text-mute"><span><b className="tabular-nums text-ink">{raised == null ? "–" : nprShort(raised)}</b> of {nprShort(goal)}</span><span className="tabular-nums">{raised == null ? "" : `${pct}%`}</span></div>
        <div className="mt-1.5"><Bar pct={pct} /></div>
      </Card>
    </motion.div>
  );
}

function Overview({ first, ideas, contribs, follows, notes, verified }: { first: string; ideas: Campaign[]; contribs: Contribution[]; follows: Follow[]; notes: Note[]; verified: boolean }) {
  const total = contribs.filter((c) => c.status === "succeeded").reduce((n, c) => n + (Number(c.amount_npr) || 0), 0);
  const series = monthly(contribs);
  const byStatus = Object.entries(ideas.reduce<Record<string, number>>((m, c) => ((m[c.status.replace(/_/g, " ")] = (m[c.status.replace(/_/g, " ")] || 0) + 1), m), {})).map(([label, value]) => ({ label, value }));
  const live = ideas.filter((c) => LIVE.includes(c.status)).length, inReview = ideas.filter((c) => REVIEW.includes(c.status)).length;
  const done = (verified ? 1 : 0) + (ideas.length > 0 ? 1 : 0) + (follows.length > 0 ? 1 : 0);
  return (
    <Stagger className="grid gap-4">
      <motion.div variants={rise} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" data-tour="kpis">
        <Kpi label="Projects started" value={<Counter value={ideas.length} />} Icon={Lightbulb} to="/dashboard/ideas" note={`${live} live · ${inReview} in review`} />
        <Kpi label="Total backed" value={nprShort(total)} Icon={Wallet} to="/dashboard/backing" note={`${contribs.filter((c) => c.status === "succeeded").length} confirmed contributions`} />
        <Kpi label="Following" value={<Counter value={follows.length} />} Icon={Heart} to="/dashboard/following" note={follows.length ? "Updates arrive in notifications" : "Follow projects to see their updates"} />
      </motion.div>
      <motion.div variants={rise} className="grid gap-4 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <Card>
          <CardHead title="Backing activity" hint="Confirmed contributions, last 6 months" right={<Pill tone="plain">NPR</Pill>} />
          <AreaTrend data={series} unit="Backed" />
          {total === 0 && <p className="m-0 mt-2 text-xs text-mute">Nothing backed yet. Contributions open once online payments are enabled.</p>}
        </Card>
        <Card>
          <CardHead title="Your projects" hint="By status" />
          <Donut data={byStatus} total={ideas.length} centre="projects" />
          {ideas.length === 0 && <p className="m-0 mt-3 text-center text-xs text-mute">No projects yet.</p>}
        </Card>
      </motion.div>
      <motion.div variants={rise}>
        <Card className="flex flex-wrap items-center gap-x-6 gap-y-3 py-4" >
          <div data-tour="checklist" className="flex flex-1 flex-wrap items-center gap-x-6 gap-y-3">
            <div className="min-w-[160px]"><b className="text-sm text-ink">Getting started</b><p className="m-0 text-xs text-mute">{done === 3 ? "All set. Nicely done." : `${3 - done} step${3 - done === 1 ? "" : "s"} to go`}</p></div>
            {([[verified, "Verify your email", "/dashboard/settings"], [ideas.length > 0, "Start your first project", "/dashboard/ideas/new"], [follows.length > 0, "Follow a project you like", "/discover"]] as Array<[boolean, string, string]>).map(([ok, text, to]) => (
              <Link key={text} to={to} className={`inline-flex items-center gap-2 text-sm ${ok ? "text-mute line-through" : "font-semibold text-ink"}`}><span className={`grid h-5 w-5 place-items-center rounded-full ${ok ? "bg-forest text-white" : "border border-line text-transparent"}`}><Check size={12} /></span>{text}</Link>
            ))}
          </div>
        </Card>
      </motion.div>
      <motion.div variants={rise} className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHead title="Latest projects" right={<Link to="/dashboard/ideas" className="text-xs font-semibold text-forest">View all</Link>} />
          {ideas.length === 0 && <div className="rounded-2xl bg-canvas p-5 text-center"><p className="m-0 mb-3 text-sm text-mute">Describe a project, add a budget and milestones, then submit it for review.</p><Link to="/dashboard/ideas/new" className="inline-flex h-10 items-center rounded-full bg-forest px-4 text-sm font-semibold text-white">Start your first project</Link></div>}
          <div className="divide-y divide-line">{ideas.slice(0, 4).map((c) => <Link key={c.id} to={`/dashboard/ideas/${c.slug}`} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"><span className="min-w-0"><b className="block truncate text-sm text-ink">{c.title}</b><small className="text-xs capitalize text-mute">{c.category || "Uncategorised"}</small></span><Pill tone={tone(c.status)}>{c.status.replace(/_/g, " ")}</Pill></Link>)}</div>
        </Card>
        <Card>
          <CardHead title="Recent notifications" right={<Link to="/dashboard/notifications" className="text-xs font-semibold text-forest">View all</Link>} />
          {notes.length === 0 && <p className="m-0 text-sm text-mute">Nothing new. Updates from projects you follow show up here.</p>}
          <div className="divide-y divide-line">{notes.slice(0, 4).map((n) => <div key={n.id} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"><span className="min-w-0"><b className="block truncate text-sm text-ink">{n.title}</b><small className="text-xs text-mute">{relative(n.created_at)}</small></span>{!n.read_at && <span className="h-2 w-2 shrink-0 rounded-full bg-sage" aria-label="Unread" />}</div>)}</div>
        </Card>
      </motion.div>
    </Stagger>
  );
}

function Projects({ ideas }: { ideas: Campaign[] }) {
  const [q, setQ] = useState(""), [f, setF] = useState("all");
  const list = ideas.filter((c) => (f === "all" || (f === "draft" ? c.status === "draft" : f === "review" ? REVIEW.includes(c.status) : f === "live" ? LIVE.includes(c.status) : c.status === "completed")) && c.title.toLowerCase().includes(q.toLowerCase()));
  const n = ideas.length;
  return (
    <div className="grid gap-4">
      <SummaryStrip items={[
        { label: "Total", value: n, of: n }, { label: "Drafts", value: ideas.filter((c) => c.status === "draft").length, of: n, tone: "mute" }, { label: "In review", value: ideas.filter((c) => REVIEW.includes(c.status)).length, of: n, tone: "amber" },
        { label: "Live", value: ideas.filter((c) => LIVE.includes(c.status)).length, of: n, tone: "sage" }, { label: "Completed", value: ideas.filter((c) => c.status === "completed").length, of: n },
      ]} />
      <div className="flex flex-wrap items-center gap-2">
        <label className="flex h-10 min-w-[200px] flex-1 items-center gap-2 rounded-full border border-line bg-white px-4 sm:max-w-xs"><Search size={14} className="text-mute" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search your projects" aria-label="Search your projects" className="min-w-0 flex-1 border-0 bg-transparent text-sm outline-none" style={{ boxShadow: "none" }} /></label>
        {([["all", "All"], ["draft", "Drafts"], ["review", "In review"], ["live", "Live"], ["done", "Completed"]] as const).map(([k, l]) => <button key={k} type="button" onClick={() => setF(k)} aria-pressed={f === k} className={`h-10 rounded-full border px-4 text-sm font-semibold transition-colors ${f === k ? "border-charcoal bg-charcoal text-white" : "border-line bg-white text-mute hover:text-ink"}`}>{l}</button>)}
      </div>
      {n === 0 && <Empty title="You haven't started a project yet" text="Drafts stay private until you publish them." action={<Link to="/dashboard/ideas/new" className="btn btn-primary">Start a project</Link>} />}
      {n > 0 && list.length === 0 && <Card><p className="m-0 text-sm text-mute">No projects match.</p></Card>}
      <Stagger className="grid gap-4 md:grid-cols-2">{list.map((c) => <ProjectCard key={c.id} c={c} />)}</Stagger>
    </div>
  );
}

function Empty({ title, text, action }: { title: string; text: string; action?: ReactNode }) {
  return <div className="panel empty"><h3 className="h3">{title}</h3><p className="muted">{text}</p>{action}</div>;
}

export default function Dashboard({ tab, sub }: { tab?: string; sub?: string }) {
  const current = NAV.some(([k]) => k === tab) ? (tab as string) : "overview";
  const { user, loading } = useSession();
  const toast = useToast();
  const [welcome, setWelcome] = useState<{ first: boolean } | null>(null);
  const [splashChecked, setSplashChecked] = useState(false);
  const [editTitle, setEditTitle] = useState("");
  useEffect(() => { if (!loading && !user) navigate("/login?next=/dashboard"); }, [loading, user]);
  useEffect(() => { if (user && !splashChecked) { const w = takeWelcome(user.id); if (w) setWelcome(w); setSplashChecked(true); } }, [user, splashChecked]);
  const verified = !!user?.email_verified;
  const ideas = useLoad(async () => (user ? rows(await get<Campaign[]>("/campaigns/mine/")) : []), [user?.id], "dashboard:ideas");
  const follows = useLoad(async () => (["overview", "following"].includes(current) && user ? rows(await get<Follow[] | { results: Follow[] }>("/community/follows/")) : []), [user?.id, current], "dashboard:follows");
  const notes = useLoad(async () => ((["overview", "notifications"].includes(current) && verified) ? await get<{ results: Note[]; unread_count: number }>("/community/notifications/") : { results: [], unread_count: 0 }), [user?.id, verified, current], "dashboard:notifications");
  const contribs = useLoad(async () => ((["overview", "backing"].includes(current) && verified) ? rows(await get<Contribution[] | { results: Contribution[] }>("/payments/contributions/")) : []), [user?.id, verified, current], "dashboard:contributions");
  const orders = useLoad(async () => (verified && current === "preorders" ? rows(await get<Order[] | { results: Order[] }>("/fulfilment/backer/orders/")) : null), [user?.id, verified, current === "preorders"]);
  const pay = useLoad(() => get<PayOptions>("/payments/options/"), []);

  if (loading || !user) return <main><PageSkeleton /></main>;
  const unread = notes.data?.unread_count ?? 0;
  const paymentsOff = pay.data ? !pay.data.checkout_enabled : false;
  const first = (user.display_name || "there").split(" ")[0];
  const done = (verified ? 1 : 0) + ((ideas.data?.length || 0) > 0 ? 1 : 0) + ((follows.data?.length || 0) > 0 ? 1 : 0);

  return (
    <>
    {welcome && <WelcomeSplash name={first} first={welcome.first} onDone={() => setWelcome(null)} />}
    <AppShell area="member" title="Dashboard" nav={NAV} current={current} base="/dashboard" tour hold={!!welcome}
      heading={current === "overview" ? `Hello, ${first}!` : current === "ideas" && sub === "new" ? "New project" : current === "ideas" && sub ? (editTitle || "Project") : HEADINGS[current]?.[0]}
      subtitle={current === "overview" ? "Track everything about your projects" : current === "ideas" && sub === "new" ? "Tell us about it. You can refine everything later." : current === "ideas" && sub ? "Edit, add rewards, post updates and submit for review" : HEADINGS[current]?.[1]}
      meta={current === "ideas" && !sub && ideas.data ? `${ideas.data.length} project${ideas.data.length === 1 ? "" : "s"}` : undefined}
      actions={current === "ideas" && !sub ? <Link to="/dashboard/ideas/new" className="inline-flex h-11 items-center gap-1.5 rounded-full bg-forest px-4 text-sm font-semibold text-white"><Plus size={15} /> New project</Link> : current === "ideas" && sub ? <Link to="/dashboard/ideas" className="inline-flex h-11 items-center rounded-full border border-line bg-white px-4 text-sm font-semibold text-ink">All projects</Link> : current === "following" || current === "backing" ? <Link to="/discover" className="btn btn-sm">Browse projects</Link> : undefined}>
      {!verified && <div className="notice warn-note">Verify your email to start projects and receive notifications. <Link to="/account" className="link-arrow">Open settings</Link></div>}
      {paymentsOff && (current === "backing" || current === "preorders" || current === "overview") && <div className="notice">{pay.data?.message || "Online payments are not enabled yet, so backing a project and pre-ordering are not open."}</div>}

      {current === "overview" && (ideas.loading || contribs.loading || follows.loading) && <PageSkeleton />}
      {current === "overview" && !(ideas.loading || contribs.loading || follows.loading) && <Overview first={first} ideas={ideas.data || []} contribs={contribs.data || []} follows={follows.data || []} notes={notes.data?.results || []} verified={verified} />}

      {current === "messages" && (verified ? <Messages id={sub} /> : <p className="muted">Verify your email to use messages.</p>)}
      {current === "settings" && <SettingsPage sub={sub} />}
      {current === "ideas" && sub === "new" && <NewProject />}
      {current === "ideas" && sub && sub !== "new" && <ProjectEditor key={sub} slug={sub} onTitle={(t) => setEditTitle(t)} />}
      {current === "ideas" && !sub && (ideas.error ? <div className="notice err">{ideas.error.message}</div> : <Projects ideas={ideas.data || []} />)}

      {current === "backing" && (
        <div className="stack">
          {contribs.error && <div className="notice err">{contribs.error.message}</div>}
          {contribs.data?.length === 0 && <Empty title="No contributions yet" text={paymentsOff ? "Backing opens once online payments are enabled. You can follow projects now to be ready." : "Find a project you believe in and back it."} action={<Link to="/discover" className="btn btn-primary">Browse projects</Link>} />}
          {contribs.data && contribs.data.length > 0 && (
            <div className="table-card"><table><thead><tr><th>Project</th><th>Date</th><th>Amount</th><th>Status</th><th /></tr></thead>
              <tbody>{contribs.data.map((c) => <tr key={c.id}><td><b>{c.campaign_title}</b></td><td>{dateLabel(c.created_at)}</td><td>{npr(c.amount_npr)}</td><td><span className={`badge ${STATUS_TONE(c.status)}`}>{c.status}</span></td><td>{c.receipt_url ? <a className="link-arrow" href={c.receipt_url}>Receipt</a> : null}</td></tr>)}</tbody></table></div>
          )}
        </div>
      )}

      {current === "preorders" && (
        <div className="stack">
          {orders.error && <div className="notice err">{orders.error.message}</div>}
          {orders.data?.length === 0 && <Empty title="No pre-orders yet" text="When you back a project that offers a product or reward, your order and its delivery status appear here." action={<Link to="/discover" className="btn btn-primary">Find products to pre-order</Link>} />}
          {orders.data && orders.data.length > 0 && (
            <div className="table-card"><table><thead><tr><th>Order</th><th>Product</th><th>Project</th><th>Amount</th><th>Delivery</th></tr></thead>
              <tbody>{orders.data.map((o) => <tr key={o.id}><td className="mono">{o.order_reference}</td><td><b>{o.reward_title}</b><small className="muted block">Qty {o.quantity}</small></td><td>{o.campaign_title}</td><td>{npr(o.amount)}</td><td><span className={`badge ${STATUS_TONE(o.fulfilment_status)}`}>{o.fulfilment_status.replace(/_/g, " ")}</span>{o.tracking_number && <small className="muted block">{o.carrier} {o.tracking_number}</small>}</td></tr>)}</tbody></table></div>
          )}
        </div>
      )}

      {current === "following" && (
        <div className="grid gap-4">
          {follows.data?.length === 0 && <Empty title="You're not following any projects" text="Follow a project to get its updates." action={<Link to="/discover" className="btn btn-primary">Browse projects</Link>} />}
          <Stagger className="grid gap-4 md:grid-cols-2">
            {follows.data?.map((f) => (
              <motion.div key={f.id} variants={rise}>
                <Card lift className="flex h-full items-center justify-between gap-3">
                  <span className="min-w-0"><Link to={`/campaign/${f.campaign_slug}`} className="block truncate text-[15px] font-bold text-ink">{f.campaign_title}</Link><small className="text-xs capitalize text-mute">{f.category} · {f.status.replace(/_/g, " ")}</small></span>
                  <button className="h-9 shrink-0 rounded-full border border-line bg-white px-4 text-sm font-semibold text-ink hover:bg-canvas" onClick={async () => { try { await del("/community/follows/", { campaign_id: f.campaign_id }); follows.reload(); toast("Unfollowed.", "ok"); } catch (e) { toast((e as Error).message, "err"); } }}>Unfollow</button>
                </Card>
              </motion.div>
            ))}
          </Stagger>
        </div>
      )}

      {current === "notifications" && (
        <div className="stack">
          {unread > 0 && <button className="btn btn-sm" style={{ justifySelf: "start" }} onClick={async () => { await post("/community/notifications/read-all/", {}); notes.reload(); }}><CheckCheck size={12} /> Mark all as read</button>}
          {notes.data?.results.length === 0 && <Empty title="You're all caught up" text="Notifications from projects you follow appear here." />}
          {notes.data?.results.map((n) => (
            <div key={n.id} className={`panel list-row static ${n.read_at ? "" : "unread"}`}><span><b>{n.title}</b><small>{n.message}</small><small>{relative(n.created_at)}</small></span>
              {!n.read_at && <button className="btn btn-sm" onClick={async () => { await patch(`/community/notifications/${n.id}/`, { read: true }); notes.reload(); }}>Mark read</button>}</div>
          ))}
        </div>
      )}
    </AppShell>
    </>
  );
}
