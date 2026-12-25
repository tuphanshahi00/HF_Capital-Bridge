import { AnimatePresence, motion } from "framer-motion";
import { Check, FileUp, ImagePlus, Plus, Send, Trash2 } from "lucide-react";
import { ChangeEvent, useEffect, useState } from "react";
import { ApiError, get, mediaUrl, patch, post, upload } from "../lib/api";
import { Campaign, CATEGORIES } from "../lib/campaigns";
import { npr, slugify } from "../lib/format";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";
import { useToast } from "../components/Toast";
import { Reveal } from "../motion/primitives";

const LOCKED = ["submitted", "under_review", "approved"];
const statusTone = (s: string) => (["published", "active", "approved", "completed"].includes(s) ? "ok" : ["rejected", "suspended"].includes(s) ? "bad" : ["draft", "changes_requested"].includes(s) ? "warn" : "info");

function Gate({ children }: { children: (id: string) => React.ReactNode }) {
  const { user, loading } = useSession();
  useEffect(() => { if (!loading && !user) navigate("/login?next=/creator"); }, [loading, user]);
  if (loading || !user) return <main className="page-top container"><div className="skeleton" style={{ height: 300 }} /></main>;
  if (!user.email_verified) return <main className="container section center-page"><span className="eyebrow">Email verification</span><h1 className="h1">Verify your email to start projects.</h1><p className="lead">We sent a link to {user.email}.</p><Link to="/account" className="btn btn-primary">Manage account</Link></main>;
  return <>{children(user.id)}</>;
}

type VerificationCase = { applicant_type: "creator" | "investor"; status: string; submitted_at?: string | null; review_reason?: string };
function Dashboard() {
  const { data, loading, error } = useLoad(() => get<Campaign[]>("/campaigns/mine/"), []);
  const kyc = useLoad(() => get<VerificationCase[]>("/auth/me/verification-cases/"), []);
  const creatorKyc = kyc.data?.find((item) => item.applicant_type === "creator");
  return (
    <main className="page-top space">
      <header className="container page-head"><span className="eyebrow">Creator</span><h1 className="h1">My projects</h1>
        <Link to="/creator/new" className="btn btn-primary"><Plus size={16} /> Start a project</Link></header>
      <section className="container space-body stack">
        <div className="panel stack">
          <div className="panel-head"><div><b>Creator identity verification</b><small className="muted block">Required before a project can be published.</small></div><span className={`badge ${statusTone(creatorKyc?.status || "not_started")}`}>{(creatorKyc?.status || "not started").replace(/_/g, " ")}</span></div>
          {kyc.loading && <p className="muted text-sm">Checking verification status…</p>}
          {kyc.error && <p className="notice err">{kyc.error.message}</p>}
          {!creatorKyc && <p className="muted text-sm">Identity verification has not been started. Secure provider onboarding is not enabled yet; you can prepare project drafts, but publication remains restricted until verification is completed.</p>}
          {creatorKyc?.review_reason && <p className="muted text-sm">Reviewer note: {creatorKyc.review_reason}</p>}
          {creatorKyc?.status === "pending_finalization" && <p className="muted text-sm">Your evidence review is complete and is awaiting independent administrator finalization.</p>}
        </div>
        {loading && <div className="skeleton" style={{ height: 140 }} />}
        {error && <div className="notice err">{error.message}</div>}
        {data?.length === 0 && <div className="panel empty"><h3 className="h3">You haven't started a project yet</h3><p className="muted">Drafts are private until you submit them for review.</p><Link to="/creator/new" className="btn btn-primary">Start your first project</Link></div>}
        {data?.map((c, i) => (
          <Reveal key={c.id} delay={i * 0.03} className="panel row">
            <div><Link to={`/creator/projects/${c.slug}`} className="link-arrow"><b>{c.title}</b></Link><p className="mono muted">{c.category || "uncategorised"} · goal {npr(c.goal_amount)}</p></div>
            <span className={`badge ${statusTone(c.status)}`}>{c.status.replace(/_/g, " ")}</span>
            <Link to={`/creator/projects/${c.slug}`} className="btn btn-sm">Open</Link>
          </Reveal>
        ))}
      </section>
    </main>
  );
}

function NewCampaign() {
  const toast = useToast();
  const [f, setF] = useState({ title: "", short_description: "", story: "", category: "community", beneficiary_name: "", goal_amount: "" });
  const [err, setErr] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const create = async (attempt = 0) => {
    setBusy(true); setErr({});
    const slug = `${slugify(f.title) || "campaign"}-${Math.random().toString(36).slice(2, 7)}`;
    try {
      const c = await post<Campaign>("/campaigns/", { ...f, slug, campaign_model: "donation", currency: "NPR" });
      navigate(`/creator/projects/${c.slug}`);
    } catch (e) {
      if (e instanceof ApiError && e.fields.slug && attempt < 2) return create(attempt + 1);
      if (e instanceof ApiError) { setErr(e.fields); toast(e.message, "err"); } else toast((e as Error).message, "err");
    } finally { setBusy(false); }
  };
  return (
    <main className="page-top space">
      <header className="container page-head"><span className="eyebrow">New project</span><h1 className="h1">Tell us about your project</h1></header>
      <form className="container narrow panel stack" onSubmit={(e) => { e.preventDefault(); void create(); }}>
        <label className="field"><input placeholder=" " value={f.title} onChange={set("title")} maxLength={200} required /><span>Project title</span>{err.title && <small>{err.title}</small>}</label>
        <label className="field"><textarea placeholder=" " value={f.short_description} onChange={set("short_description")} maxLength={300} required /><span>One-sentence summary</span>{err.short_description && <small>{err.short_description}</small>}</label>
        <label className="field"><textarea className="tall" placeholder=" " value={f.story} onChange={set("story")} required /><span>Your story (you can refine it later)</span>{err.story && <small>{err.story}</small>}</label>
        <label className="field"><select value={f.category} onChange={set("category")}>{CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}</select><span>Category</span></label>
        <label className="field"><input placeholder=" " value={f.beneficiary_name} onChange={set("beneficiary_name")} required /><span>Who benefits?</span>{err.beneficiary_name && <small>{err.beneficiary_name}</small>}</label>
        <label className="field"><input placeholder=" " inputMode="decimal" value={f.goal_amount} onChange={set("goal_amount")} required /><span>Funding goal (NPR)</span>{err.goal_amount && <small>{err.goal_amount}</small>}</label>
        <button className="btn btn-primary btn-lg" disabled={busy || !f.title || !f.goal_amount || !f.story}>{busy ? "Creating…" : "Create draft"}</button>
      </form>
    </main>
  );
}

type Row = Record<string, string>;
function RowsEditor({ rows, setRows, cols, blank, label }: { rows: Row[]; setRows: (r: Row[]) => void; cols: [string, string, "text" | "number" | "date" | "area"][]; blank: Row; label: string }) {
  return (
    <div className="rows-editor">
      <AnimatePresence initial={false}>
        {rows.map((r, i) => (
          <motion.div key={r.id || `n${i}`} layout initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} className="rows-item panel">
            {cols.map(([k, name, type]) => type === "area"
              ? <label className="field" key={k}><textarea placeholder=" " value={r[k] || ""} onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)))} /><span>{name}</span></label>
              : <label className="field" key={k}><input placeholder=" " type={type} value={r[k] || ""} onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)))} /><span>{name}</span></label>)}
            <button className="btn btn-sm btn-ghost" onClick={() => setRows(rows.filter((_, j) => j !== i))} aria-label="Remove"><Trash2 size={14} /></button>
          </motion.div>
        ))}
      </AnimatePresence>
      <button className="btn btn-sm" onClick={() => setRows([...rows, { ...blank }])}><Plus size={12} /> Add {label}</button>
    </div>
  );
}

const STEPS = ["basics", "story", "plan", "media", "evidence", "submit"] as const;
type Step = (typeof STEPS)[number];
type Evidence = { id: string; evidence_type: string; original_filename: string; status: string };

function Editor({ slug }: { slug: string }) {
  const toast = useToast();
  const { data, loading, error, reload } = useLoad(() => get<Campaign & { beneficiary_relationship?: string; beneficiary_consent?: boolean }>(`/campaigns/${slug}/studio/`), [slug]);
  const evidence = useLoad(async () => { const r = await get<Evidence[] | { results: Evidence[] }>(`/campaigns/${slug}/evidence/`); return Array.isArray(r) ? r : r.results || []; }, [slug]);
  const [step, setStep] = useState<Step>("basics");
  const [f, setF] = useState<Record<string, string | boolean>>({});
  const [budget, setBudget] = useState<Row[]>([]);
  const [miles, setMiles] = useState<Row[]>([]);
  const [faqs, setFaqs] = useState<Row[]>([]);
  const [busy, setBusy] = useState(false);
  const [missing, setMissing] = useState<Record<string, string>>({});
  const [confirm, setConfirm] = useState(false);

  useEffect(() => {
    if (!data) return;
    setF({ title: data.title, short_description: data.short_description, story: data.story, category: data.category, location: data.location, beneficiary_name: data.beneficiary_name,
      beneficiary_relationship: data.beneficiary_relationship || "", goal_amount: data.goal_amount, deadline: data.deadline || "", beneficiary_consent: !!data.beneficiary_consent });
    setBudget(data.budget_items.map((b) => ({ id: b.id, label: b.label, amount: b.amount, details: b.details })));
    setMiles(data.milestones.map((m) => ({ id: m.id, title: m.title, due_date: m.due_date || "", description: m.description })));
    setFaqs(data.faqs.map((q) => ({ id: q.id, question: q.question, answer: q.answer })));
  }, [data]);

  if (loading) return <main className="page-top container"><div className="skeleton" style={{ height: 400 }} /></main>;
  if (error || !data) return <main className="container section center-page"><h1 className="h1">Can't open this project.</h1><p className="lead">{error?.message}</p><Link to="/creator" className="btn">Back</Link></main>;

  const locked = LOCKED.includes(data.status);
  const clean = (rows: Row[]) => rows.map(({ id, ...rest }) => ({ ...(id ? { id } : {}), ...Object.fromEntries(Object.entries(rest).map(([k, v]) => [k, v === "" && (k === "due_date") ? null : v])) }));
  // An untouched "Add milestone" row is only a UI placeholder, not a record.
  // Do not send it to DRF, where required title/description fields correctly fail validation.
  const cleanMilestones = (rows: Row[]) => clean(rows.filter((row) =>
    Boolean((row.title || "").trim() || (row.description || "").trim() || (row.due_date || "").trim())
  ));
  const save = async (payload: Record<string, unknown>, ok = "Saved.") => {
    setBusy(true);
    try { await patch(`/campaigns/${slug}/studio/`, payload); toast(ok, "ok"); reload(); }
    catch (e) { toast((e as Error).message, "err"); } finally { setBusy(false); }
  };
  const input = (k: string, label: string, type = "text") => (
    <label className="field"><input placeholder=" " type={type} value={String(f[k] ?? "")} onChange={(e) => setF({ ...f, [k]: e.target.value })} disabled={locked} /><span>{label}</span></label>
  );
  const uploadFile = async (e: ChangeEvent<HTMLInputElement>, path: string, extra: Record<string, string>) => {
    const file = e.target.files?.[0]; e.target.value = "";
    if (!file) return;
    const form = new FormData(); form.append("file", file); Object.entries(extra).forEach(([k, v]) => form.append(k, v));
    setBusy(true);
    try { await upload(path, form); toast("Uploaded.", "ok"); reload(); evidence.reload(); } catch (x) { toast((x as Error).message, "err"); } finally { setBusy(false); }
  };
  const submit = async () => {
    setBusy(true); setMissing({});
    try { await post(`/campaigns/${slug}/submit/`, { confirm_accuracy: true }); toast("Submitted for review.", "ok"); reload(); }
    catch (e) {
      if (e instanceof ApiError) { const sr = (e.data as { submission_requirements?: Record<string, string> })?.submission_requirements; if (sr) setMissing(sr); toast(sr ? "A few things are still missing." : e.message, "err"); }
    } finally { setBusy(false); }
  };

  const covers = data.media.filter((m) => m.kind === "cover");
  return (
    <main className="page-top space editor">
      <header className="container page-head">
        <Link to="/creator/projects" className="link-arrow">← All projects</Link>
        <h1 className="h1">{data.title || "Untitled project"}</h1>
        <div className="row-inline"><span className={`badge ${statusTone(data.status)}`}>{data.status.replace(/_/g, " ")}</span>{["published", "active"].includes(data.status) && <Link to={`/campaign/${data.slug}`} className="link-arrow">View public page</Link>}</div>
      </header>
      <div className="container editor-grid">
        <nav className="steps" aria-label="Steps">{STEPS.map((s, i) => (
          <button key={s} className={step === s ? "on" : ""} onClick={() => setStep(s)}><span className="mono">{String(i + 1).padStart(2, "0")}</span>{s}{step === s && <motion.i layoutId="step-ink" className="step-ink" />}</button>
        ))}</nav>
        <div className="editor-pane">
          {locked && <div className="notice" style={{ marginBottom: 20 }}>This project is {data.status.replace(/_/g, " ")}, so editing is locked until the review finishes.</div>}
          <AnimatePresence mode="wait">
            <motion.div key={step} initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }} transition={{ duration: 0.3 }} className="panel stack">
              {step === "basics" && (<>
                {input("title", "Title")}
                <label className="field"><textarea placeholder=" " value={String(f.short_description ?? "")} onChange={(e) => setF({ ...f, short_description: e.target.value })} disabled={locked} maxLength={300} /><span>Summary</span></label>
                <label className="field"><select value={String(f.category ?? "")} onChange={(e) => setF({ ...f, category: e.target.value })} disabled={locked}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select><span>Category</span></label>
                {input("location", "Location (district / town)")}{input("beneficiary_name", "Who benefits?")}{input("beneficiary_relationship", "Your relationship to them")}
                {input("goal_amount", "Goal (NPR)")}{input("deadline", "Deadline", "date")}
                <label className="check"><input type="checkbox" checked={!!f.beneficiary_consent} onChange={(e) => setF({ ...f, beneficiary_consent: e.target.checked })} disabled={locked} /> The beneficiary has agreed to share their information.</label>
                <button className="btn btn-primary" disabled={busy || locked} onClick={() => save({ title: f.title, short_description: f.short_description, category: f.category, location: f.location, beneficiary_name: f.beneficiary_name, beneficiary_relationship: f.beneficiary_relationship, goal_amount: f.goal_amount, deadline: f.deadline || null, beneficiary_consent: f.beneficiary_consent })}>Save basics</button>
              </>)}
              {step === "story" && (<>
                <p className="muted">Plain text. Blank lines make paragraphs; <code>**bold**</code> and <code>- lists</code> are supported.</p>
                <label className="field"><textarea className="tall" placeholder=" " value={String(f.story ?? "")} onChange={(e) => setF({ ...f, story: e.target.value })} disabled={locked} /><span>Your story</span></label>
                <button className="btn btn-primary" disabled={busy || locked} onClick={() => save({ story: f.story })}>Save story</button>
              </>)}
              {step === "plan" && (<>
                <h3 className="h3">Budget</h3><RowsEditor rows={budget} setRows={setBudget} label="budget line" blank={{ label: "", amount: "", details: "" }} cols={[["label", "Item", "text"], ["amount", "Amount (NPR)", "number"], ["details", "Details", "text"]]} />
                <h3 className="h3">Milestones</h3><RowsEditor rows={miles} setRows={setMiles} label="milestone" blank={{ title: "", due_date: "", description: "" }} cols={[["title", "Milestone", "text"], ["due_date", "Due date", "date"], ["description", "What happens", "area"]]} />
                <h3 className="h3">Questions &amp; answers</h3><RowsEditor rows={faqs} setRows={setFaqs} label="question" blank={{ question: "", answer: "" }} cols={[["question", "Question", "text"], ["answer", "Answer", "area"]]} />
                <button className="btn btn-primary" disabled={busy || locked} onClick={() => {
                  const enteredMilestones = miles.filter((row) =>
                    Boolean((row.title || "").trim() || (row.description || "").trim() || (row.due_date || "").trim())
                  );
                  const incomplete = enteredMilestones.some((row) =>
                    !(row.title || "").trim() || !(row.description || "").trim()
                  );
                  if (incomplete) {
                    toast("Each milestone needs both a title and a description. Empty milestone rows are ignored.", "err");
                    return;
                  }
                  void save({ budget_items: clean(budget), milestones: cleanMilestones(miles), faqs: clean(faqs) }, "Plan saved.");
                }}>Save plan</button>
              </>)}
              {step === "media" && (<>
                <p className="muted">A cover image is required. JPEG, PNG or WebP.</p>
                <div className="media-grid">{data.media.map((m) => m.mime_type.startsWith("image") && m.file_url ? <img key={m.id} src={mediaUrl(m.file_url)} alt={m.alt_text} /> : null)}</div>
                <label className="btn dropzone"><ImagePlus size={18} /> {covers.length ? "Replace cover" : "Upload cover image"}<input type="file" accept="image/jpeg,image/png,image/webp" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/media/`, { kind: "cover", alt_text: String(f.title || "") })} /></label>
                <label className="btn dropzone"><ImagePlus size={18} /> Add gallery image<input type="file" accept="image/jpeg,image/png,image/webp" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/media/`, { kind: "gallery" })} /></label>
              </>)}
              {step === "evidence" && (<>
                <p className="muted">Private documents that show the beneficiary agreed or authorised you. Only you and assigned reviewers can open them. PDF or image.</p>
                {evidence.data?.map((d) => <div key={d.id} className="row panel"><div><b>{d.original_filename}</b><p className="mono muted">{d.evidence_type.replace(/_/g, " ")}</p></div><span className={`badge ${d.status === "verified" ? "ok" : "warn"}`}>{d.status}</span></div>)}
                <label className="btn dropzone"><FileUp size={18} /> Upload beneficiary consent<input type="file" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/evidence/`, { evidence_type: "beneficiary_consent" })} /></label>
                <label className="btn dropzone"><FileUp size={18} /> Upload beneficiary authority<input type="file" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/evidence/`, { evidence_type: "beneficiary_authority" })} /></label>
              </>)}
              {step === "submit" && (<>
                <h3 className="h3">Ready for review?</h3>
                <ul className="checklist">
                  {[["Title and summary", !!data.title && !!data.short_description], ["Story", !!data.story], ["Cover image", covers.length > 0], ["Budget line(s)", data.budget_items.length > 0], ["Milestone(s)", data.milestones.length > 0], ["Beneficiary consent", !!data.beneficiary_consent], ["Private evidence", (evidence.data?.length || 0) > 0]].map(([l, ok]) => <li key={String(l)} className={ok ? "ok" : ""}><Check size={14} /> {l}</li>)}
                </ul>
                {Object.keys(missing).length > 0 && <div className="notice err"><div>{Object.entries(missing).map(([k, v]) => <p key={k}><b>{k.replace(/_/g, " ")}:</b> {v}</p>)}</div></div>}
                <label className="check"><input type="checkbox" checked={confirm} onChange={(e) => setConfirm(e.target.checked)} disabled={locked} /> I confirm the information is accurate.</label>
                <button className="btn btn-primary btn-lg" disabled={busy || locked || !confirm} onClick={submit}><Send size={16} /> Submit for review</button>
              </>)}
            </motion.div>
          </AnimatePresence>
        </div>
      </div>
    </main>
  );
}

export default function Creator({ target }: { target?: string }) {
  return <Gate>{() => (!target ? <Dashboard /> : target === "new" ? <NewCampaign /> : <Editor slug={target} />)}</Gate>;
}
