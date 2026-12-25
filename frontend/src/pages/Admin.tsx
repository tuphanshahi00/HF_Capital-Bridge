import { Forbidden } from "../components/ErrorViews";
import { ClipboardCheck, CreditCard, FileText, Flag, Lightbulb, LayoutDashboard, LifeBuoy, ScrollText, Users, ShieldCheck } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { useToast } from "../components/Toast";
import { ApiError, get, mediaUrl, post } from "../lib/api";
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

type QItem = { slug: string; title: string; creator_name?: string; goal_amount?: string; status?: string; submitted_at?: string | null; short_description?: string; story?: string; beneficiary_name?: string; beneficiary_relationship?: string; beneficiary_consent?: boolean; beneficiary_verification_status?: string; budget_items?: Array<{ id: string; label: string; amount: string; details: string }>; milestones?: Array<{ id: string; title: string; due_date: string | null; description: string }> };
type Reviewer = { id: string; email: string; display_name?: string; status: string; roles: string[] };
type ReviewEvent = { id: string; decision: string; note: string; reviewer_name: string; reviewer_email: string; created_at: string };
type EvidenceItem = { id: string; evidence_type: string; original_filename: string; mime_type: string; file_size: number; status: string; review_note: string; reviewed_by_name?: string | null; created_at: string };
const listRows = <T,>(value: T[] | { results?: T[] } | undefined): T[] => !value ? [] : Array.isArray(value) ? value : value.results || [];

function ReviewQueueItem({ c, canAssign, reviewers, reviewersLoading, reloadQueue }: { c: QItem; canAssign: boolean; reviewers: Reviewer[]; reviewersLoading: boolean; reloadQueue: () => void }) {
  const toast = useToast();
  const [note, setNote] = useState("");
  const [reviewerId, setReviewerId] = useState("");
  const [assignmentNote, setAssignmentNote] = useState("");
  const [busy, setBusy] = useState("");
  const [historyRows, setHistoryRows] = useState<ReviewEvent[] | null>(null);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [evidenceRows, setEvidenceRows] = useState<EvidenceItem[] | null>(null);
  const [evidenceLoading, setEvidenceLoading] = useState(false);
  const [evidenceError, setEvidenceError] = useState("");
  const [evidenceNotes, setEvidenceNotes] = useState<Record<string, string>>({});
  const assigned = historyRows?.find((event) => event.decision === "assigned");
  const fetchHistory = async () => {
    setHistoryLoading(true); setHistoryError("");
    try { setHistoryRows(listRows(await get<ReviewEvent[] | { results?: ReviewEvent[] }>(`/campaigns/${c.slug}/review-history/`))); }
    catch (e) { setHistoryError((e as Error).message); }
    finally { setHistoryLoading(false); }
  };
  const loadHistory = () => { if (historyRows === null && !historyLoading) void fetchHistory(); };
  const fetchEvidence = async () => {
    setEvidenceLoading(true); setEvidenceError("");
    try { setEvidenceRows(listRows(await get<EvidenceItem[] | { results?: EvidenceItem[] }>(`/campaigns/${c.slug}/evidence/`))); }
    catch (e) { setEvidenceError((e as Error).message); }
    finally { setEvidenceLoading(false); }
  };
  const loadEvidence = () => { if (evidenceRows === null && !evidenceLoading) void fetchEvidence(); };

  const decide = async (decision: string) => {
    if (decision !== "approved" && !note.trim()) { toast("Add a note for the creator first.", "err"); return; }
    setBusy(decision);
    try { await post(`/campaigns/${c.slug}/review/`, { decision, note }); toast("Decision recorded.", "ok"); reloadQueue(); void fetchHistory(); }
    catch (e) { toast((e as Error).message, "err"); } finally { setBusy(""); }
  };
  const reviewEvidence = async (item: EvidenceItem, decision: "verified" | "changes_requested" | "rejected") => {
    const evidenceNote = (evidenceNotes[item.id] || "").trim();
    if (decision !== "verified" && !evidenceNote) { toast("Add a reason before requesting changes or rejecting evidence.", "err"); return; }
    setBusy(`evidence-${item.id}`);
    try {
      await post(`/campaigns/${c.slug}/evidence/${item.id}/review/`, { decision, note: evidenceNote });
      toast("Evidence review recorded.", "ok"); void fetchEvidence(); reloadQueue();
    } catch (e) { toast((e as Error).message, "err"); }
    finally { setBusy(""); }
  };
  const assign = async () => {
    if (!reviewerId) { toast("Choose an active verification reviewer.", "err"); return; }
    setBusy("assign");
    try {
      await post(`/campaigns/${c.slug}/review-assignment/`, { reviewer_id: reviewerId, note: assignmentNote.trim() });
      toast("Reviewer assigned.", "ok"); setAssignmentNote(""); reloadQueue(); void fetchHistory();
    } catch (e) { toast((e as Error).message, "err"); }
    finally { setBusy(""); }
  };

  return <div className="panel stack">
    <div className="panel-head"><div><b>{c.title}</b><small className="muted block">{c.creator_name} {c.goal_amount ? `· Goal ${npr(c.goal_amount)}` : ""} {c.submitted_at ? `· Submitted ${dateLabel(c.submitted_at)}` : ""}</small><small className="muted block">{c.status?.replace(/_/g, " ") || "awaiting review"} · private review</small></div><span className={`badge ${c.beneficiary_verification_status === "verified" ? "ok" : "warn"}`}>Beneficiary: {(c.beneficiary_verification_status || "pending").replace(/_/g, " ")}</span></div>
    <details className="rounded-xl border border-line px-3 py-2"><summary className="cursor-pointer text-sm font-semibold">Campaign details</summary><div className="mt-3 grid gap-3 text-sm"><div><b>Summary</b><p className="m-0 mt-1 text-mute">{c.short_description || "No summary supplied."}</p></div><div><b>Beneficiary</b><p className="m-0 mt-1 text-mute">{c.beneficiary_name || "Not supplied"}{c.beneficiary_relationship ? ` · ${c.beneficiary_relationship}` : ""}</p><small className="text-mute">Consent confirmed: {c.beneficiary_consent ? "Yes" : "No"}</small></div><div><b>Project story</b><p className="m-0 mt-1 whitespace-pre-line text-mute">{c.story || "No story supplied."}</p></div><div><b>Budget</b>{c.budget_items?.length ? <ul className="m-0 mt-1 list-disc pl-5 text-mute">{c.budget_items.map((row) => <li key={row.id}>{row.label}: {npr(row.amount)}{row.details ? ` — ${row.details}` : ""}</li>)}</ul> : <p className="m-0 mt-1 text-mute">No budget items supplied.</p>}</div><div><b>Milestones</b>{c.milestones?.length ? <ul className="m-0 mt-1 list-disc pl-5 text-mute">{c.milestones.map((row) => <li key={row.id}>{row.title}{row.due_date ? ` · ${dateLabel(row.due_date)}` : ""}{row.description ? ` — ${row.description}` : ""}</li>)}</ul> : <p className="m-0 mt-1 text-mute">No milestones supplied.</p>}</div></div></details>
    <details className="rounded-xl border border-line px-3 py-2" onToggle={(event) => { if (event.currentTarget.open) loadEvidence(); }}><summary className="cursor-pointer text-sm font-semibold">Private beneficiary evidence</summary><div className="mt-3 grid gap-3"><p className="m-0 text-xs text-mute">Files are accessible only to campaign principals and authorized reviewers. Open them only when needed for review.</p>
      {evidenceLoading && <div className="skeleton" style={{ height: 70 }} />}
      {evidenceError && <div className="notice err">Evidence could not be loaded: {evidenceError}</div>}
      {evidenceRows && !evidenceRows.length && <p className="m-0 text-sm text-mute">No evidence files have been submitted.</p>}
      {evidenceRows?.map((item) => <div className="rounded-xl border border-line p-3" key={item.id}><div className="flex flex-wrap items-center justify-between gap-2"><span><b className="text-sm">{item.evidence_type.replace(/_/g, " ")}</b><small className="block text-xs text-mute">{item.original_filename} · {(item.file_size / 1024).toFixed(1)} KB</small></span><span className={`badge ${TONE(item.status)}`}>{item.status.replace(/_/g, " ")}</span></div><a className="link-arrow mt-2 inline-flex" href={mediaUrl(`/api/v1/campaigns/${c.slug}/evidence/${item.id}/file/`)} target="_blank" rel="noreferrer">Download private evidence</a>{item.review_note && <p className="m-0 mt-2 text-xs text-mute">Review note: {item.review_note}</p>}{item.status === "pending" && <div className="mt-3 grid gap-2"><input className="plain-input" value={evidenceNotes[item.id] || ""} onChange={(e) => setEvidenceNotes({ ...evidenceNotes, [item.id]: e.target.value })} placeholder="Evidence review note (required for changes / rejection)" maxLength={2000} /><div className="row-inline"><button className="btn btn-primary btn-sm" disabled={!!busy} onClick={() => void reviewEvidence(item, "verified")}>Verify evidence</button><button className="btn btn-sm" disabled={!!busy} onClick={() => void reviewEvidence(item, "changes_requested")}>Request changes</button><button className="btn btn-ghost btn-sm" disabled={!!busy} onClick={() => void reviewEvidence(item, "rejected")}>Reject evidence</button></div></div>}</div>)}
    </div></details>
    {canAssign && <div className="rounded-2xl border border-line bg-[var(--bg-surface-muted)] p-4 stack">
      <div><b className="text-sm">Reviewer assignment</b><p className="m-0 mt-1 text-xs text-mute">Only active users with the verification reviewer role can be assigned. Reassignment is recorded in the review history.</p></div>
      {assigned && <p className="m-0 text-sm text-ink">Latest assignment: <b>{assigned.reviewer_name || assigned.reviewer_email}</b> <span className="text-mute">({assigned.reviewer_email})</span></p>}
      {reviewersLoading && <p className="m-0 text-xs text-mute">Loading eligible reviewers…</p>}
      {!reviewersLoading && !reviewers.length && <p className="m-0 text-xs text-mute">No active verification reviewers are available.</p>}
      <div className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]">
        <select className="plain-input" value={reviewerId} onChange={(e) => setReviewerId(e.target.value)} aria-label="Select verification reviewer"><option value="">Choose reviewer</option>{reviewers.map((reviewer) => <option key={reviewer.id} value={reviewer.id}>{reviewer.display_name || reviewer.email} · {reviewer.email}</option>)}</select>
        <input className="plain-input" value={assignmentNote} onChange={(e) => setAssignmentNote(e.target.value)} placeholder="Assignment note (optional)" maxLength={1000} />
        <button className="btn btn-sm" disabled={busy !== "" || !reviewerId} onClick={() => void assign()}>{busy === "assign" ? "Assigning…" : "Assign reviewer"}</button>
      </div>
    </div>}
    <label className="field"><textarea placeholder=" " value={note} onChange={(e) => setNote(e.target.value)} /><span>Note to the creator</span></label>
    <div className="row-inline"><button className="btn btn-primary btn-sm" disabled={!!busy || c.beneficiary_verification_status !== "verified"} onClick={() => void decide("approved")}>Approve</button><button className="btn btn-sm" disabled={!!busy} onClick={() => void decide("changes_requested")}>Request changes</button><button className="btn btn-sm btn-ghost" disabled={!!busy} onClick={() => void decide("rejected")}>Reject</button></div>
    {c.beneficiary_verification_status !== "verified" && <p className="m-0 text-xs text-mute">Campaign approval is unavailable until beneficiary evidence is verified and beneficiary consent is confirmed.</p>}
    <details className="rounded-xl border border-line px-3 py-2" onToggle={(event) => { if (event.currentTarget.open) loadHistory(); }}><summary className="cursor-pointer text-sm font-semibold">Review history{historyRows ? ` (${historyRows.length})` : ""}</summary><div className="mt-3 grid gap-2">{historyLoading && <p className="m-0 text-xs text-mute">Loading review history…</p>}{historyError && <p className="m-0 text-xs text-[var(--accent-danger)]">{historyError}</p>}{historyRows?.map((event) => <div className="border-t border-line pt-2 text-xs" key={event.id}><b className="capitalize">{event.decision.replace(/_/g, " ")}</b><span className="text-mute"> · {event.reviewer_name} · {dateLabel(event.created_at)}</span>{event.note && <p className="m-0 mt-1 whitespace-pre-line text-mute">{event.note}</p>}</div>)}{historyRows && !historyRows.length && <p className="m-0 text-xs text-mute">No review events recorded.</p>}</div></details>
  </div>;
}

function ReviewQueue({ canAssign }: { canAssign: boolean }) {
  const { data, loading, error, reload } = useLoad(async () => listRows(await get<QItem[] | { results?: QItem[] }>("/campaigns/review-queue/")), []);
  const reviewers = useLoad(async () => {
    if (!canAssign) return [];
    const result = await get<{ results?: Reviewer[] }>("/admin/users/?status=active");
    return (result.results || []).filter((user) => user.status === "active" && user.roles.includes("verification_reviewer"));
  }, [canAssign]);
  if (loading) return <div className="skeleton" style={{ height: 160 }} />;
  if (error) return <div className="notice err">{error instanceof ApiError && error.status === 403 ? "Your role doesn't include the review queue." : error.message}</div>;
  if (!data?.length) return <div className="panel empty"><p className="muted">No projects are waiting for review.</p></div>;
  return <div className="stack">
    {canAssign && reviewers.error && <div className="notice err">Unable to load eligible reviewers: {reviewers.error.message}</div>}
    {data.map((campaign) => <ReviewQueueItem key={campaign.slug} c={campaign} canAssign={canAssign} reviewers={reviewers.data || []} reviewersLoading={reviewers.loading} reloadQueue={reload} />)}
  </div>;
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
  const [applicantFilter, setApplicantFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [search, setSearch] = useState("");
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
  const pendingReview = rows.filter((item) => item.status === "pending_review").length;
  const pendingFinalization = rows.filter((item) => item.status === "pending_finalization").length;
  const filtered = rows.filter((item) => (applicantFilter === "all" || item.applicant_type === applicantFilter)
    && (statusFilter === "all" || item.status === statusFilter)
    && (!search.trim() || `${item.applicant_name || ""} ${item.applicant_email}`.toLowerCase().includes(search.trim().toLowerCase())));
  return <div className="stack">
    <div className="notice">Identity documents are held by the approved verification provider, not this dashboard. This queue displays workflow metadata only.</div>
    <div className="grid gap-3 sm:grid-cols-3"><div className="panel"><small className="muted">Total cases</small><div className="h2">{rows.length}</div></div><div className="panel"><small className="muted">Evidence review pending</small><div className="h2">{pendingReview}</div></div><div className="panel"><small className="muted">Independent finalization</small><div className="h2">{pendingFinalization}</div></div></div>
    <div className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_180px_210px]"><input className="plain-input" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search applicant name or email" aria-label="Search identity cases"/><select className="plain-input" value={applicantFilter} onChange={(e) => setApplicantFilter(e.target.value)} aria-label="Filter applicant type"><option value="all">All applicant types</option><option value="creator">Creators</option><option value="investor">Investors</option></select><select className="plain-input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} aria-label="Filter verification status"><option value="all">All statuses</option>{["pending_review", "pending_finalization", "verified", "changes_requested", "rejected"].map((value) => <option key={value} value={value}>{value.replace(/_/g, " ")}</option>)}</select></div>
    {!filtered.length && <div className="panel empty"><p className="muted">No identity cases match these filters.</p></div>}
    {filtered.map((item) => <section className="panel stack" key={item.id}>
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
      {current === "review" && <ReviewQueue canAssign={!!user.is_superuser || (user.roles || []).includes("administrator")} />}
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
