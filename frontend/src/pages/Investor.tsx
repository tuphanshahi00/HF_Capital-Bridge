import { useEffect, type ReactNode } from "react";
import { Bell, Compass, Heart, LayoutDashboard, Receipt, Package, Settings, ShieldCheck, ArrowUpRight } from "lucide-react";
import { AppShell, ShellNav } from "../components/AppShell";
import { Settings as SettingsPage } from "../components/Settings";
import { get } from "../lib/api";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";
import { dateLabel, npr, nprShort, relative } from "../lib/format";

type Follow = { id: string; campaign_id?: string; campaign_slug: string; campaign_title: string; category: string; status: string };
type Contribution = { id: string; campaign_title: string; amount_npr: string; status: string; created_at: string; receipt_url?: string | null };
type Order = { id: string; order_reference: string; campaign_title: string; reward_title: string; amount: string; quantity: number; fulfilment_status: string; tracking_number?: string; carrier?: string; created_at: string };
type Note = { id: string; title: string; message: string; target_path: string; read_at: string | null; created_at: string };
type VerificationCase = { id: string; applicant_type: "creator" | "investor"; status: string; submitted_at?: string | null; review_reason?: string };
type PayOptions = { checkout_enabled: boolean; message?: string };
const rows = <T,>(value: T[] | { results?: T[] }) => Array.isArray(value) ? value : value.results || [];
const nav: ShellNav = [
  ["overview", "Overview", LayoutDashboard], ["backing", "Contributions", Receipt],
  ["preorders", "Pre-orders", Package], ["following", "Saved & following", Heart],
  ["notifications", "Notifications", Bell], ["verification", "Verification", ShieldCheck],
  ["settings", "Settings", Settings],
];
const statusTone = (value: string) => ["verified", "succeeded", "delivered", "completed"].includes(value) ? "ok" : ["rejected", "failed", "cancelled"].includes(value) ? "bad" : ["pending", "pending_review", "pending_finalization", "changes_requested"].includes(value) ? "warn" : "info";
function Empty({ title, body, action }: { title: string; body: string; action?: ReactNode }) {
  return <div className="panel empty"><h3 className="h3">{title}</h3><p className="muted">{body}</p>{action}</div>;
}

export default function Investor({ tab, sub }: { tab?: string; sub?: string }) {
  const current = nav.some(([key]) => key === tab) ? (tab as string) : "overview";
  const { user, loading } = useSession();
  useEffect(() => { if (!loading && !user) navigate("/login?next=/investor"); }, [loading, user]);
  const verifiedEmail = !!user?.email_verified;
  const follows = useLoad(async () => (["overview", "following"].includes(current) && user) ? rows(await get<Follow[] | { results: Follow[] }>("/community/follows/")) : [], [user?.id, current], "investor:follows");
  const contributions = useLoad(async () => (["overview", "backing"].includes(current) && verifiedEmail) ? rows(await get<Contribution[] | { results: Contribution[] }>("/payments/contributions/")) : [], [user?.id, verifiedEmail, current], "investor:contributions");
  const orders = useLoad(async () => (["overview", "preorders"].includes(current) && verifiedEmail) ? rows(await get<Order[] | { results: Order[] }>("/fulfilment/backer/orders/")) : [], [user?.id, verifiedEmail, current], "investor:preorders");
  const notifications = useLoad(async () => (["overview", "notifications"].includes(current) && verifiedEmail) ? await get<{ results: Note[]; unread_count: number }>("/community/notifications/") : { results: [], unread_count: 0 }, [user?.id, verifiedEmail, current], "investor:notifications");
  const verification = useLoad(async () => (["overview", "verification"].includes(current) && verifiedEmail) ? await get<VerificationCase[]>("/auth/me/verification-cases/") : [], [user?.id, verifiedEmail, current], "investor:verification");
  const paymentOptions = useLoad(() => get<PayOptions>("/payments/options/"), []);
  if (loading || !user) return <main className="app-boot"><span className="spin" /></main>;
  const investorCase = verification.data?.find((item) => item.applicant_type === "investor");
  const checkoutEnabled = paymentOptions.data?.checkout_enabled === true;
  const totalConfirmed = (contributions.data || []).filter((item) => item.status === "succeeded").reduce((sum, item) => sum + Number(item.amount_npr || 0), 0);
  const heading: Record<string, [string, string]> = {
    overview: [`Welcome, ${(user.display_name || "Investor").split(" ")[0]}`, "Your followed projects, contributions and account status."],
    backing: ["Contributions", "A record of your contributions and their current status."],
    preorders: ["Pre-orders", "Track reward orders and delivery updates."],
    following: ["Saved & following", "Projects you follow and want to keep up with."],
    notifications: ["Notifications", "Updates from projects and your account."],
    verification: ["Investor verification", "Your identity-verification status and next steps."],
    settings: ["Account settings", "Manage your profile and account security."],
  };
  return <AppShell area="investor" title="Investor" nav={nav} current={current} base="/investor" heading={heading[current][0]} subtitle={heading[current][1]} actions={current === "following" || current === "backing" ? <Link to="/discover" className="btn btn-sm">Discover projects</Link> : undefined}>
    {!verifiedEmail && <div className="notice warn-note">Verify your email to access investor activity and verification. <Link to="/account" className="link-arrow">Open account settings</Link></div>}
    {current === "overview" && <div className="stack">
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="panel"><small className="muted">Confirmed contributions</small><div className="h2">{nprShort(totalConfirmed)}</div><small className="muted">NPR · confirmed only</small></div>
        <div className="panel"><small className="muted">Following</small><div className="h2">{follows.data?.length ?? "—"}</div><Link className="link-arrow" to="/investor/following">View followed projects</Link></div>
        <div className="panel"><small className="muted">Investor verification</small><div className="h2 capitalize">{investorCase?.status?.replace(/_/g, " ") || "Not started"}</div><Link className="link-arrow" to="/investor/verification">View status</Link></div>
      </div>
      {!checkoutEnabled && <div className="notice">{paymentOptions.data?.message || "Online payments are not enabled. You can discover and follow projects, but cannot make a contribution or payment yet."}</div>}
      <div className="panel stack"><div className="flex items-center justify-between gap-3"><h2 className="h3">Explore projects</h2><Link to="/discover" className="link-arrow">Browse all <ArrowUpRight size={14}/></Link></div><p className="muted">Discover donation and reward-based projects. Equity-based opportunities are not available in this release.</p></div>
      <div className="grid gap-3 md:grid-cols-2"><div className="panel"><h3 className="h3">Recent contributions</h3>{(contributions.data || []).slice(0, 4).map((item) => <div className="list-row" key={item.id}><span><b>{item.campaign_title}</b><small>{dateLabel(item.created_at)}</small></span><span className="text-right"><b>{npr(item.amount_npr)}</b><small className={`badge ${statusTone(item.status)}`}>{item.status}</small></span></div>)}{!contributions.data?.length && <p className="muted">No contributions recorded yet.</p>}</div>
        <div className="panel"><h3 className="h3">Recent activity</h3>{(notifications.data?.results || []).slice(0, 4).map((item) => <div className="list-row" key={item.id}><span><b>{item.title}</b><small>{item.message}</small><small>{relative(item.created_at)}</small></span></div>)}{!notifications.data?.results.length && <p className="muted">No new activity yet.</p>}</div></div>
    </div>}
    {current === "backing" && <div className="stack">{!checkoutEnabled && <div className="notice">Payments are currently disabled. Existing contribution records remain visible; new payments cannot be made.</div>}{contributions.error && <div className="notice err">{contributions.error.message}</div>}{!contributions.data?.length && <Empty title="No contributions yet" body="Explore projects and follow the ones you care about. Contributions will be available when payments are enabled." action={<Link to="/discover" className="btn btn-primary">Discover projects</Link>}/>}{!!contributions.data?.length && <div className="table-card"><table><thead><tr><th>Project</th><th>Date</th><th>Amount</th><th>Status</th><th>Receipt</th></tr></thead><tbody>{contributions.data.map((item) => <tr key={item.id}><td>{item.campaign_title}</td><td>{dateLabel(item.created_at)}</td><td>{npr(item.amount_npr)}</td><td><span className={`badge ${statusTone(item.status)}`}>{item.status}</span></td><td>{item.receipt_url ? <a className="link-arrow" href={item.receipt_url}>View receipt</a> : "—"}</td></tr>)}</tbody></table></div>}</div>}
    {current === "preorders" && <div className="stack">{orders.error && <div className="notice err">{orders.error.message}</div>}{!orders.data?.length && <Empty title="No pre-orders yet" body="When eligible reward orders exist, their status and delivery details will appear here." action={<Link to="/discover" className="btn btn-primary">Discover projects</Link>}/>}{!!orders.data?.length && <div className="table-card"><table><thead><tr><th>Order</th><th>Reward</th><th>Project</th><th>Amount</th><th>Delivery</th></tr></thead><tbody>{orders.data.map((item) => <tr key={item.id}><td>{item.order_reference}</td><td>{item.reward_title} · Qty {item.quantity}</td><td>{item.campaign_title}</td><td>{npr(item.amount)}</td><td><span className={`badge ${statusTone(item.fulfilment_status)}`}>{item.fulfilment_status.replace(/_/g, " ")}</span>{item.tracking_number && <small className="block muted">{item.carrier} {item.tracking_number}</small>}</td></tr>)}</tbody></table></div>}</div>}
    {current === "following" && <div className="grid gap-3 md:grid-cols-2">{!follows.data?.length && <Empty title="No followed projects" body="Follow projects from Discover to keep their updates together here." action={<Link to="/discover" className="btn btn-primary">Discover projects</Link>}/>}{follows.data?.map((item) => <div className="panel flex items-center justify-between gap-3" key={item.id}><span className="min-w-0"><Link className="font-semibold" to={`/campaign/${item.campaign_slug}`}>{item.campaign_title}</Link><small className="block muted">{item.category} · {item.status.replace(/_/g, " ")}</small></span><Link className="btn btn-sm" to={`/campaign/${item.campaign_slug}`}>Open</Link></div>)}</div>}
    {current === "notifications" && <div className="stack">{notifications.error && <div className="notice err">{notifications.error.message}</div>}{!notifications.data?.results.length && <Empty title="You're all caught up" body="Project and account updates will appear here."/>}{notifications.data?.results.map((item) => <div className={`panel list-row ${item.read_at ? "" : "unread"}`} key={item.id}><span><b>{item.title}</b><small>{item.message}</small><small>{relative(item.created_at)}</small></span>{!item.read_at && <span className="badge warn">New</span>}</div>)}</div>}
    {current === "verification" && <div className="stack"><div className="panel"><div className="flex items-center gap-2"><ShieldCheck size={22}/><h2 className="h3">Identity verification</h2></div><p className="muted">Investor verification submissions are paused until an approved secure identity-verification provider is configured. Do not send identity documents or ID numbers through this page.</p><div className="flex flex-wrap items-center gap-2"><span className={`badge ${statusTone(investorCase?.status || "not_started")}`}>{investorCase?.status?.replace(/_/g, " ") || "Not started"}</span><span className="muted text-xs">Provider submissions currently disabled</span></div>{investorCase?.review_reason && <div className="notice">Reviewer feedback: {investorCase.review_reason}</div>}</div><div className="panel"><h3 className="h3">What happens next?</h3><ol className="list-decimal pl-5 text-sm text-mute"><li>Capital Bridge configures an approved verification provider.</li><li>You complete verification through the provider's secure flow.</li><li>A reviewer checks the case and a separate administrator finalizes it.</li></ol></div></div>}
    {current === "settings" && <SettingsPage sub={sub} basePath="/investor/settings" />}
  </AppShell>;
}
