import { useEffect, useState, type ReactNode } from "react";
import { Bell, FileText, Gift, LayoutDashboard, Plus, Settings as SettingsIcon, ShieldCheck, Sparkles } from "lucide-react";
import { AppShell, type ShellNav } from "../components/AppShell";
import { Settings as SettingsPage } from "../components/Settings";
import { NewProject, ProjectEditor } from "../components/dash/ProjectEditor";
import { get } from "../lib/api";
import { Campaign } from "../lib/campaigns";
import { dateLabel, npr } from "../lib/format";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";

type VerificationCase = { id: string; applicant_type: "creator" | "investor"; status: string; review_reason?: string; submitted_at?: string | null };
type CreatorUpdate = { id: string; title: string; body: string; is_public: boolean; created_at: string; campaign_title: string; campaign_slug: string };
type CreatorNote = { id: string; title: string; message: string; read_at: string | null; created_at: string };
type CreatorOrder = { id: string; order_reference: string; campaign_title: string; reward_title: string; amount: string; quantity: number; fulfilment_status: string; carrier?: string; tracking_number?: string; created_at: string; backer_name?: string };
type ListResult<T> = T[] | { results?: T[] };
const rows = <T,>(value: ListResult<T> | undefined): T[] => !value ? [] : Array.isArray(value) ? value : value.results || [];
const nav: ShellNav = [
  ["overview", "Overview", LayoutDashboard], ["projects", "My projects", FileText],
  ["updates", "Project updates", Bell], ["orders", "Reward orders", Gift], ["notifications", "Notifications", Sparkles],
  ["verification", "Verification", ShieldCheck], ["settings", "Settings", SettingsIcon],
];
const tone = (status: string) => ["published", "active", "approved", "verified", "shipped", "delivered", "completed"].includes(status) ? "ok" : ["rejected", "suspended", "failed", "cancelled"].includes(status) ? "bad" : ["draft", "changes_requested", "pending_review", "pending_finalization", "submitted", "under_review"].includes(status) ? "warn" : "info";
function Empty({ title, body, action }: { title: string; body: string; action?: ReactNode }) {
  return <div className="panel empty"><h2 className="h3">{title}</h2><p className="muted">{body}</p>{action}</div>;
}

export default function CreatorPanel({ tab, sub }: { tab?: string; sub?: string }) {
  const current = nav.some(([key]) => key === tab) ? tab as string : tab === "new" ? "projects" : "overview";
  const { user, loading } = useSession();
  const [editTitle, setEditTitle] = useState("");
  useEffect(() => { if (!loading && !user) navigate("/login?next=/creator"); }, [loading, user]);
  const emailVerified = !!user?.email_verified;
  const projects = useLoad(async () => user ? rows(await get<ListResult<Campaign>>("/campaigns/mine/")) : [], [user?.id]);
  const verification = useLoad(async () => (current === "verification" && emailVerified) ? get<VerificationCase[]>("/auth/me/verification-cases/") : [], [user?.id, emailVerified, current], "creator:verification");
  const updates = useLoad(async () => (current === "updates" && emailVerified) ? get<{ results?: CreatorUpdate[] }>("/campaigns/updates/mine/") : { results: [] }, [user?.id, emailVerified, current], "creator:updates");
  const orders = useLoad(async () => (current === "orders" && emailVerified) ? get<{ results?: CreatorOrder[] }>("/fulfilment/creator/orders/") : { results: [] }, [user?.id, emailVerified, current], "creator:orders");
  const notifications = useLoad(async () => (current === "notifications" && emailVerified) ? get<{ results?: CreatorNote[] }>("/community/notifications/") : { results: [] }, [user?.id, emailVerified, current], "creator:notifications");

  if (loading || !user) return <main className="app-boot"><span className="spin" /></main>;
  const projectRows = projects.data || [];
  const creatorCase = verification.data?.find((item) => item.applicant_type === "creator");
  const updateRows = updates.data?.results || [];
  const orderRows = orders.data?.results || [];
  const live = projectRows.filter((item) => ["published", "active"].includes(item.status)).length;
  const review = projectRows.filter((item) => ["submitted", "under_review"].includes(item.status)).length;
  const approved = projectRows.filter((item) => item.status === "approved").length;
  const draft = projectRows.filter((item) => ["draft", "changes_requested"].includes(item.status)).length;
  const heading: Record<string, [string, string]> = {
    overview: [`Welcome, ${(user.display_name || "Creator").split(" ")[0]}`, "Manage your projects, review progress and keep supporters informed."],
    projects: [sub && sub !== "new" ? editTitle || "Project workspace" : sub === "new" || tab === "new" ? "Start a project" : "My projects", "Create, edit and track your project submissions."],
    updates: ["Project updates", "Review the updates you have shared with supporters."],
    orders: ["Reward orders", "View supporter orders and fulfilment progress."],
    notifications: ["Notifications", "Updates and account activity."],
    verification: ["Creator verification", "Check the identity-verification gate for publishing."],
    settings: ["Creator settings", "Manage your profile and account security."],
  };
  const projectBase = "/creator/projects";

  return <AppShell area="creator" title="Creator workspace" nav={nav} current={current} base="/creator"
    heading={heading[current][0]} subtitle={heading[current][1]}
    meta={current === "projects" && !sub && tab !== "new" ? `${projectRows.length} project${projectRows.length === 1 ? "" : "s"}` : undefined}
    actions={current === "projects" && !sub && tab !== "new" ? <Link to="/creator/new" className="inline-flex h-11 items-center gap-1.5 rounded-full bg-forest px-4 text-sm font-semibold text-white"><Plus size={15} /> New project</Link> : current === "projects" && sub && sub !== "new" ? <Link to={projectBase} className="btn btn-sm">All projects</Link> : undefined}>
    {!emailVerified && <div className="notice warn-note">Verify your email before creating or managing projects. <Link to="/account" className="link-arrow">Open account settings</Link></div>}

    {current === "overview" && <div className="stack">
      <div className="notice">Online payment collection is disabled in this release. Publishing a project does not enable checkout or payouts.</div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <div className="panel"><small className="muted">Total projects</small><div className="h2">{projectRows.length}</div><Link to={projectBase} className="link-arrow">View projects</Link></div>
        <div className="panel"><small className="muted">Live projects</small><div className="h2">{live}</div><small className="muted">Approved and published</small></div>
        <div className="panel"><small className="muted">In review</small><div className="h2">{review}</div><small className="muted">Awaiting reviewer action</small></div>
        <div className="panel"><small className="muted">Approved</small><div className="h2">{approved}</div><small className="muted">Ready for creator publication checks</small></div>
        <div className="panel"><small className="muted">Drafts / changes</small><div className="h2">{draft}</div><small className="muted">Private until approved</small></div>
      </div>
      {projects.error && <div className="notice err">{projects.error.message}</div>}
      {projects.loading && <div className="skeleton" style={{ height: 150 }} />}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="panel stack"><div className="flex items-center justify-between gap-3"><h2 className="h3">Recent projects</h2><Link to={projectBase} className="link-arrow">View all</Link></div>
          {!projects.loading && !projectRows.length ? <p className="muted">You haven't created a project yet.</p> : projectRows.slice(0, 5).map((item) => <div className="list-row" key={item.id}><span className="min-w-0"><b>{item.title}</b><small>{item.category} · Goal {npr(item.goal_amount)}</small></span><span className={`badge ${tone(item.status)}`}>{item.status.replace(/_/g, " ")}</span></div>)}
          <Link to="/creator/new" className="btn btn-primary"><Plus size={15}/> Create a project</Link>
        </div>
        <div className="panel stack"><div className="flex items-center gap-2"><ShieldCheck size={20}/><h2 className="h3">Publishing verification</h2></div>
          <div><span className={`badge ${tone(creatorCase?.status || "not_started")}`}>{creatorCase?.status?.replace(/_/g, " ") || "Not started"}</span></div>
          <p className="muted">Creator identity verification is required before publication. Secure provider onboarding is currently disabled; do not upload identity documents here.</p>
          {creatorCase?.review_reason && <div className="notice">Reviewer feedback: {creatorCase.review_reason}</div>}
          <Link to="/creator/verification" className="link-arrow">View verification status</Link>
        </div>
      </div>
      <div className="panel flex flex-wrap items-center gap-3"><Sparkles size={20}/><span className="min-w-0 flex-1"><b className="block">Build trust with regular updates</b><small className="muted">Keep supporters informed after your project is approved and published.</small></span><Link to="/creator/updates" className="btn btn-sm">View updates</Link></div>
    </div>}

    {current === "projects" && (tab === "new" || sub === "new") && <NewProject basePath={projectBase} />}
    {current === "projects" && sub && sub !== "new" && <ProjectEditor key={sub} slug={sub} basePath={projectBase} onTitle={(title) => setEditTitle(title)} />}
    {current === "projects" && !sub && tab !== "new" && <div className="stack">
      {projects.error && <div className="notice err">{projects.error.message}</div>}
      {projects.loading && <div className="skeleton" style={{ height: 180 }} />}
      {!projects.loading && !projects.data?.length && <Empty title="Your creator workspace starts here" body="Create a project draft, add its story, budget, milestones and beneficiary evidence, then submit it for review." action={<Link to="/creator/new" className="btn btn-primary"><Plus size={15}/> Start your first project</Link>} />}
      {!!projects.data?.length && <div className="grid gap-3 md:grid-cols-2">{projects.data.map((item) => <Link to={`${projectBase}/${item.slug}`} className="panel block transition-transform hover:-translate-y-0.5" key={item.id}><div className="flex items-start justify-between gap-3"><b>{item.title}</b><span className={`badge ${tone(item.status)}`}>{item.status.replace(/_/g, " ")}</span></div><p className="muted mt-2 text-sm">{item.category} · Goal {npr(item.goal_amount)}</p><span className="link-arrow">Open project workspace</span></Link>)}</div>}
    </div>}

    {current === "updates" && <div className="stack">{updates.error && <div className="notice err">{updates.error.message}</div>}{!updateRows.length && <Empty title="No project updates yet" body="Updates you draft or publish from a project's Updates step will appear here." action={<Link to={projectBase} className="btn btn-primary">Open a project</Link>} />}{updateRows.map((item) => <article className="panel" key={item.id}><div className="flex flex-wrap items-start justify-between gap-2"><div><b>{item.title}</b><small className="block muted">{item.campaign_title} · {dateLabel(item.created_at)}</small></div><span className={`badge ${item.is_public ? "ok" : "info"}`}>{item.is_public ? "Public" : "Draft"}</span></div><p className="muted mt-3 whitespace-pre-line">{item.body}</p><Link to={`${projectBase}/${item.campaign_slug}`} className="link-arrow">Manage project</Link></article>)}</div>}

    {current === "orders" && <div className="stack">{!emailVerified && <div className="notice">Verify your email to access reward fulfilment records.</div>}{orders.error && <div className="notice err">{orders.error.message}</div>}{!orderRows.length && <Empty title="No reward orders yet" body="When your approved reward-based projects receive eligible orders, their fulfilment details will appear here. Payments are currently disabled." action={<Link to={projectBase} className="btn btn-primary">View projects</Link>} />}{!!orderRows.length && <div className="table-card overflow-x-auto"><table><thead><tr><th>Order</th><th>Reward</th><th>Project</th><th>Backer</th><th>Amount</th><th>Fulfilment</th></tr></thead><tbody>{orderRows.map((item) => <tr key={item.id}><td className="mono">{item.order_reference}</td><td>{item.reward_title} · Qty {item.quantity}</td><td>{item.campaign_title}</td><td>{item.backer_name || "Supporter"}</td><td>{npr(item.amount)}</td><td><span className={`badge ${tone(item.fulfilment_status)}`}>{item.fulfilment_status.replace(/_/g, " ")}</span>{item.tracking_number && <small className="block muted">{item.carrier} {item.tracking_number}</small>}</td></tr>)}</tbody></table></div>}</div>}

    {current === "verification" && <div className="stack"><div className="panel"><div className="flex items-center gap-2"><ShieldCheck size={22}/><h2 className="h3">Creator identity verification</h2></div><p className="muted">Identity verification is required before publication. Provider onboarding remains disabled until a secure approved provider and the required legal/security reviews are in place. Do not send ID documents or identity numbers through this page.</p><div className="flex flex-wrap items-center gap-2"><span className={`badge ${tone(creatorCase?.status || "not_started")}`}>{creatorCase?.status?.replace(/_/g, " ") || "Not started"}</span><span className="muted text-xs">Provider submissions disabled</span></div>{creatorCase?.review_reason && <div className="notice">Reviewer feedback: {creatorCase.review_reason}</div>}{verification.error && <div className="notice err">{verification.error.message}</div>}</div><div className="panel"><h3 className="h3">What happens next?</h3><ol className="list-decimal pl-5 text-sm text-mute"><li>Capital Bridge configures an approved verification provider.</li><li>You complete verification through that provider's secure flow.</li><li>A reviewer checks the case and a separate administrator finalizes it.</li></ol></div></div>}
    {current === "notifications" && <div className="stack">{notifications.error && <div className="notice err">{notifications.error.message}</div>}{!notifications.data?.results?.length && <Empty title="No notifications yet" body="Project and account notifications will appear here."/>}{notifications.data?.results?.map((item) => <div className={`panel list-row ${item.read_at ? "" : "unread"}`} key={item.id}><span><b>{item.title}</b><small>{item.message}</small><small>{dateLabel(item.created_at)}</small></span>{!item.read_at && <span className="badge warn">New</span>}</div>)}</div>}
    {current === "settings" && <SettingsPage sub={sub} basePath="/creator/settings" />}
  </AppShell>;
}
