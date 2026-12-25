import { Forbidden } from "../components/ErrorViews";
import { ClipboardCheck, CreditCard, FileText, Flag, Lightbulb, LayoutDashboard, LifeBuoy, ScrollText, Users, ShieldCheck } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { useToast } from "../components/Toast";
import { ApiError, get, post } from "../lib/api";
import { dateLabel, npr } from "../lib/format";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { canAccessAdminSection } from "../lib/adminAccess";
import { useLoad } from "../lib/useLoad";
import { PanelShell } from "./Dashboard";
import { Donut } from "../components/dash/chartsLazy";
import { Card, CardHead, Kpi, Stagger, rise } from "../components/dash/ui";
import { motion } from "framer-motion";

const NAV: Array<[string, string, typeof Users]> = [
  ["overview", "Overview", LayoutDashboard], ["review", "Review queue", ClipboardCheck], ["kyc", "Identity checks", ShieldCheck], ["ideas", "All projects", Lightbulb], ["users", "Users", Users],
  ["reports", "Reports", Flag], ["payments", "Payments", CreditCard], ["support", "Support", LifeBuoy], ["audit", "Audit log", ScrollText],
];
type Row = Record<string, unknown>;
type Col = [key: string, label: string, render?: (v: unknown, row: Row) => ReactNode];
const TONE = (s: string) => (["published", "active", "approved", "succeeded", "resolved", "identity_verified", "completed", "success"].includes(s) ? "ok" : ["rejected", "failed", "inactive", "suspended", "denied", "failure"].includes(s) ? "bad" : ["draft", "pending", "requested", "email_unverified", "open", "changes_requested"].includes(s) ? "warn" : "info");
const status = (v: unknown) => <span className={`badge ${TONE(String(v))}`}>{String(v ?? "").replace(/_/g, " ")}</span>;
const date = (v: unknown) => (v ? dateLabel(String(v)) : "–");
const money = (v: unknown) => (v == null || v === "" ? "–" : npr(String(v)));

function Data({ path, cols, empty, filter }: { path: string; cols: Col[]; empty: string; filter?: (r: Row) => boolean }) {
  const { data, loading, error } = useLoad(() => get<{ results: Row[] } | Row[]>(path), [path]);
  if (loading) return <div className="skeleton" style={{ height: 200 }} />;
  if (error) return <div className="notice err">{error instanceof ApiError && error.status === 403 ? "Your role doesn't include this section." : error.message}</div>;
  const all = Array.isArray(data) ? data : data?.results || [];
  const list = filter ? all.filter(filter) : all;
  if (!list.length) return <div className="panel empty"><p className="muted">{empty}</p></div>;
  return (
    <div className="table-card"><table><thead><tr>{cols.map(([k, l]) => <th key={k}>{l}</th>)}</tr></thead>
      <tbody>{list.map((r, i) => <tr key={String(r.id ?? i)}>{cols.map(([k, , render]) => <td key={k}>{render ? render(r[k], r) : String(r[k] ?? "–")}</td>)}</tr>)}</tbody></table></div>
  );
}

const iconFor = (label: string) => { const l = label.toLowerCase(); return l.includes("user") ? Users : l.includes("review") ? ClipboardCheck : l.includes("campaign") || l.includes("project") ? Lightbulb : l.includes("report") ? Flag : l.includes("support") ? LifeBuoy : l.includes("refund") || l.includes("payout") || l.includes("contribution") || l.includes("payment") || l.includes("order") ? CreditCard : LayoutDashboard; };
function Overview() {
  const m = useLoad(() => get<{ metrics: Array<{ key: string; label: string; value: number }> }>("/admin/dashboard/"), []);
  const a = useLoad(() => get<{ metrics?: Array<{ key: string; label: string; value: number | string }>; campaign_statuses?: Array<{ status: string; total: number }> }>("/admin/analytics/"), []);
  const statuses = (a.data?.campaign_statuses || []).map((s) => ({ label: s.status.replace(/_/g, " "), value: s.total }));
  const max = Math.max(1, ...statuses.map((s) => s.value));
  const total = statuses.reduce((n, s) => n + s.value, 0);
  return (
    <>
      {m.error && <div className="notice err">{m.error.message}</div>}
      {m.loading && <div className="skeleton" style={{ height: 120 }} />}
      <Stagger className="grid gap-4">
        <motion.div variants={rise} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{m.data?.metrics.map((x) => <Kpi key={x.key} label={x.label} value={x.value} Icon={iconFor(x.label)} />)}</motion.div>
        {statuses.length > 0 && (
          <motion.div variants={rise} className="grid gap-4 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
            <Card>
              <CardHead title="Projects by status" hint="Every project on the platform" />
              <div className="grid gap-3">{statuses.map((s) => <div key={s.label} className="grid grid-cols-[130px_1fr_32px] items-center gap-3 text-sm"><span className="capitalize text-mute">{s.label}</span><div className="h-2 overflow-hidden rounded-full bg-canvas"><motion.div className="h-full rounded-full bg-forest" initial={{ width: 0 }} animate={{ width: `${(s.value / max) * 100}%` }} transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }} /></div><b className="text-right tabular-nums text-ink">{s.value}</b></div>)}</div>
            </Card>
            <Card><CardHead title="Share by status" /><Donut data={statuses} total={total} centre="projects" /></Card>
          </motion.div>
        )}
      </Stagger>
      {a.error && !(a.error instanceof ApiError && a.error.status === 403) && <div className="notice err">{a.error.message}</div>}
    </>
  );
}

type QItem = { slug: string; title: string; creator_name?: string; goal_amount?: string };
function ReviewQueue() {
  const toast = useToast();
  const { data, loading, error, reload } = useLoad(async () => { const r = await get<QItem[] | { results: QItem[] }>("/campaigns/review-queue/"); return Array.isArray(r) ? r : r.results || []; }, []);
  const [note, setNote] = useState<Record<string, string>>({});
  const decide = async (slug: string, decision: string) => {
    if (decision !== "approved" && !(note[slug] || "").trim()) { toast("Add a note for the creator first.", "err"); return; }
    try { await post(`/campaigns/${slug}/review/`, { decision, note: note[slug] || "" }); toast("Decision recorded.", "ok"); reload(); } catch (e) { toast((e as Error).message, "err"); }
  };
  if (loading) return <div className="skeleton" style={{ height: 160 }} />;
  if (error) return <div className="notice err">{error instanceof ApiError && error.status === 403 ? "Your role doesn't include the review queue." : error.message}</div>;
  if (!data?.length) return <div className="panel empty"><p className="muted">No projects are waiting for review.</p></div>;
  return (
    <div className="stack">{data.map((c) => (
      <div key={c.slug} className="panel stack">
        <div className="panel-head"><div><b>{c.title}</b><small className="muted block">{c.creator_name} {c.goal_amount ? `· Goal ${npr(c.goal_amount)}` : ""}</small></div><Link to={`/campaign/${c.slug}`} className="link-arrow">Open page</Link></div>
        <label className="field"><textarea placeholder=" " value={note[c.slug] || ""} onChange={(e) => setNote({ ...note, [c.slug]: e.target.value })} /><span>Note to the creator</span></label>
        <div className="row-inline"><button className="btn btn-primary btn-sm" onClick={() => void decide(c.slug, "approved")}>Approve</button><button className="btn btn-sm" onClick={() => void decide(c.slug, "changes_requested")}>Request changes</button><button className="btn btn-sm btn-ghost" onClick={() => void decide(c.slug, "rejected")}>Reject</button></div>
      </div>))}
    </div>
  );
}

function Ideas() {
  const [q, setQ] = useState(""); const [st, setSt] = useState("");
  const path = `/admin/campaigns/?${new URLSearchParams({ ...(q ? { search: q } : {}), ...(st ? { status: st } : {}) })}`;
  return (
    <div className="stack">
      <div className="row-inline"><input className="plain-input" placeholder="Search title or creator email" value={q} onChange={(e) => setQ(e.target.value)} style={{ minWidth: 260 }} />
        <select className="plain-input" value={st} onChange={(e) => setSt(e.target.value)}><option value="">All statuses</option>{["draft", "submitted", "under_review", "changes_requested", "approved", "published", "rejected", "completed"].map((s) => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}</select></div>
      <Data path={path} empty="No projects match." cols={[["title", "Project"], ["creator_name", "Creator"], ["category", "Category"], ["status", "Status", status], ["created_at", "Created", date]]} />
    </div>
  );
}

type KycCase = { id: string; applicant_email: string; applicant_name?: string; applicant_type: "creator" | "investor"; status: string; submitted_at?: string; reviewed_by?: string | null; evidence_reference_present: boolean; policy_version: string };
function IdentityChecks({ canFinalize, currentEmail }: { canFinalize: boolean; currentEmail: string }) {
  const toast = useToast();
  const { data, loading, error, reload } = useLoad(() => get<KycCase[]>("/admin/identity-verification-cases/"), []);
  const [reason, setReason] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string>("");
  const decide = async (item: KycCase, decision: "verified" | "changes_requested" | "rejected") => {
    const note = (reason[item.id] || "").trim();
    if (note.length < 5) { toast("Enter a review reason of at least 5 characters.", "err"); return; }
    setBusy(item.id);
    try {
      const result = await post<{ status: string }>(`/admin/identity-verification-cases/${item.id}/review/`, { decision, reason: note });
      toast(result.status === "pending_finalization" ? "Evidence review recorded. A different administrator must finalize this case." : "Verification decision recorded.", "ok");
      reload();
    } catch (e) { toast((e as Error).message, "err"); } finally { setBusy(""); }
  };
  if (loading) return <div className="skeleton" style={{ height: 180 }} />;
  if (error) return <div className="notice err">{error instanceof ApiError && error.status === 403 ? "Your role cannot access identity verification." : error.message}</div>;
  const rows = data || [];
  if (!rows.length) return <div className="panel empty"><h3 className="h3">No identity checks yet</h3><p className="muted">Submitted creator and investor verification cases will appear here.</p></div>;
  return <div className="stack">
    <div className="notice">Identity documents are held by the approved verification provider, not this dashboard. This queue displays workflow metadata only.</div>
    {rows.map((item) => <section className="panel stack" key={item.id}>
      <div className="panel-head"><div><b>{item.applicant_name || item.applicant_email}</b><small className="muted block">{item.applicant_email} · {item.applicant_type} · {item.submitted_at ? dateLabel(item.submitted_at) : "Not submitted"}</small></div><span className={`badge ${TONE(item.status)}`}>{item.status.replace(/_/g, " ")}</span></div>
      <div className="row-inline text-sm text-mute"><span>Provider reference: {item.evidence_reference_present ? "Present" : "Missing"}</span><span>Policy: {item.policy_version || "–"}</span>{item.reviewed_by && <span>Reviewed by: {item.reviewed_by}</span>}</div>
      {item.status === "pending_review" && <><label className="field"><textarea placeholder=" " value={reason[item.id] || ""} onChange={(e) => setReason({ ...reason, [item.id]: e.target.value })} /><span>Evidence review reason</span></label><div className="row-inline"><button className="btn btn-primary btn-sm" disabled={busy === item.id} onClick={() => void decide(item, "verified")}>Pass to finalization</button><button className="btn btn-sm" disabled={busy === item.id} onClick={() => void decide(item, "changes_requested")}>Request changes</button><button className="btn btn-ghost btn-sm" disabled={busy === item.id} onClick={() => void decide(item, "rejected")}>Reject</button></div></>}
      {item.status === "pending_finalization" && <><p className="muted text-sm">Independent administrator finalization required. The reviewer cannot finalize their own decision.</p>{canFinalize && item.reviewed_by?.toLowerCase() !== currentEmail.toLowerCase() ? <><label className="field"><textarea placeholder=" " value={reason[item.id] || ""} onChange={(e) => setReason({ ...reason, [item.id]: e.target.value })} /><span>Independent finalization reason</span></label><button className="btn btn-primary btn-sm" disabled={busy === item.id} onClick={() => void decide(item, "verified")}>Finalize as verified</button></> : <p className="muted text-sm">{!canFinalize ? "Your role cannot finalize identity checks." : "You performed the first review. A different administrator must finalize this case."}</p>}</>}
    </section>)}
  </div>;
}

function Payments() {
  const [t, setT] = useState<"payments" | "refunds" | "payouts">("payments");
  return (
    <div className="stack">
      <div className="notice">Read-only. Refund and payout approvals need the three-person finance workflow, which is not part of this panel.</div>
      <div className="seg">{(["payments", "refunds", "payouts"] as const).map((k) => <button key={k} className={t === k ? "on" : ""} onClick={() => setT(k)}>{k}</button>)}</div>
      {t === "payments" && <Data path="/admin/payments/" empty="No payment attempts." cols={[["reference", "Reference"], ["campaign_title", "Project"], ["amount", "Amount", money], ["provider", "Provider"], ["status", "Status", status], ["created_at", "Date", date]]} />}
      {t === "refunds" && <Data path="/admin/refunds/" empty="No refunds." cols={[["reference", "Reference"], ["amount", "Amount", money], ["status", "Status", status], ["requested_at", "Requested", date]]} />}
      {t === "payouts" && <Data path="/admin/payouts/" empty="No payouts." cols={[["creator_name", "Creator"], ["amount", "Amount", money], ["status", "Status", status], ["requested_at", "Requested", date]]} />}
    </div>
  );
}

export default function Admin({ tab }: { tab?: string }) {
  const { user, loading, isStaff } = useSession();
  const requested = NAV.some(([k]) => k === tab) ? (tab as string) : "overview";
  const current = canAccessAdminSection(requested, user?.roles || [], !!user?.is_superuser) ? requested : "overview";
  const visibleNav = NAV.filter(([key]) => canAccessAdminSection(key, user?.roles || [], !!user?.is_superuser));
  useEffect(() => { if (!loading && !user) navigate("/login?next=/admin"); }, [loading, user]);
  useEffect(() => { if (!loading && user && requested !== current) navigate("/admin", { replace: true }); }, [loading, user, requested, current]);
  if (loading || !user) return <main className="dash"><div className="skeleton" style={{ height: 320, flex: 1, margin: 32 }} /></main>;
  if (!isStaff) return <Forbidden area="the admin panel" />;
  return (
    <PanelShell title="Admin panel" nav={visibleNav} current={current} base="/admin" heading={current === "overview" ? "Admin overview" : undefined} subtitle="Platform operations for staff" actions={<Link to="/studio" className="hidden h-11 items-center gap-1.5 rounded-full border border-line bg-white px-4 text-sm font-semibold text-ink sm:inline-flex"><FileText size={14} /> Content studio</Link>}>
      {current === "overview" && <Overview />}
      {current === "review" && <ReviewQueue />}
      {current === "kyc" && <IdentityChecks canFinalize={!!user.is_superuser || (user.roles || []).includes("administrator")} currentEmail={user.email || ""} />}
      {current === "ideas" && <Ideas />}
      {current === "users" && <Data path="/admin/users/" empty="No users." cols={[["display_name", "Name"], ["email", "Email"], ["role", "Role"], ["email_verified", "Verified"], ["status", "Account", status]]} />}
      {current === "reports" && <Data path="/admin/reports/" empty="No open reports." cols={[["campaign_title", "Project"], ["reason", "Reason"], ["status", "Status", status], ["created_at", "Reported", date]]} />}
      {current === "payments" && <Payments />}
      {current === "support" && <Data path="/admin/support/" empty="No support tickets." cols={[["subject", "Subject"], ["status", "Status", status], ["created_at", "Opened", date]]} />}
      {current === "audit" && <Data path="/admin/audit-logs/" empty="No audit events." cols={[["created_at", "When", date], ["actor", "Actor"], ["action", "Action"], ["target_type", "Target"], ["outcome", "Outcome", status]]} />}
    </PanelShell>
  );
}
