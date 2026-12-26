import { useAutosave } from "./useAutosave";
import { AnimatePresence, motion } from "framer-motion";
import { BookOpen, Check, Eye, FileUp, Gift, ImagePlus, ListChecks, Megaphone, PenLine, Plus, Send, Trash2, Wallet, type LucideIcon } from "lucide-react";
import { ChangeEvent, useEffect, useState } from "react";
import { ApiError, del, get, mediaUrl, patch, post, upload } from "../../lib/api";
import { invalidateCampaignListCache, Campaign, CampaignUpdate, CATEGORIES } from "../../lib/campaigns";
import { slugify } from "../../lib/format";
import { Link, navigate } from "../../lib/router";
import { useSession } from "../../lib/session";
import { useLoad } from "../../lib/useLoad";
import { useToast } from "../Toast";
import { Card, CardHead, EASE, Pill } from "./ui";

export const LOCKED = ["submitted", "under_review", "approved"];
export const PUBLIC = ["published", "active"];
export const statusTone = (s: string): "good" | "warn" | "bad" | "plain" => (["published", "active", "approved", "completed"].includes(s) ? "good" : ["rejected", "suspended"].includes(s) ? "bad" : ["draft", "changes_requested"].includes(s) ? "warn" : "plain");

const Field = ({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) => (
  <label className="grid gap-1.5 text-sm"><span className="font-semibold text-ink">{label}</span>{children}{hint && <small className="text-xs text-mute">{hint}</small>}</label>
);
const inputCls = "h-11 w-full rounded-[14px] border border-line bg-white px-3.5 text-sm text-ink outline-none transition-colors focus:border-forest disabled:bg-canvas disabled:text-mute";
const areaCls = "w-full rounded-[14px] border border-line bg-white px-3.5 py-3 text-sm text-ink outline-none transition-colors focus:border-forest disabled:bg-canvas";
const primary = "inline-flex h-11 items-center justify-center gap-2 rounded-full bg-forest px-5 text-sm font-semibold text-white transition-transform duration-200 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-45";
const ghost = "inline-flex h-10 items-center justify-center gap-1.5 rounded-full border border-line bg-white px-4 text-sm font-semibold text-ink hover:bg-canvas disabled:opacity-45";

/** Signed-in, email-verified gate shared by the new-project and edit screens. */
function VerifiedOnly({ children }: { children: React.ReactNode }) {
  const { user } = useSession();
  if (user && !user.email_verified) return <Card><h3 className="m-0 text-base font-bold">Verify your email to start projects</h3><p className="mb-3 mt-1 text-sm text-mute">We sent a code to {user.email}. Enter it on the verification page, then come back here.</p><Link to="/verify-email" className={primary}>Enter my code</Link></Card>;
  return <>{children}</>;
}

export function NewProject({ basePath = "/dashboard/ideas" }: { basePath?: string }) {
  const toast = useToast();
  const [f, setF] = useState({ title: "", short_description: "", story: "", category: "community", beneficiary_name: "", goal_amount: "", campaign_model: "donation" });
  const [err, setErr] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [cover, setCover] = useState<File | null>(null);
  const [coverUrl, setCoverUrl] = useState("");
  useEffect(() => {
    if (!cover) { setCoverUrl(""); return; }
    const url = URL.createObjectURL(cover);
    setCoverUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [cover]);
  const set = (k: string) => (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const create = async (publish: boolean, attempt = 0): Promise<void> => {
    setBusy(true); setErr({});
    const slug = `${slugify(f.title) || "project"}-${Math.random().toString(36).slice(2, 7)}`;
    try {
      const c = await post<Campaign>("/campaigns/", { ...f, slug, currency: "NPR" });
      try {
        if (cover) {
          const form = new FormData();
          form.append("file", cover); form.append("kind", "cover"); form.append("alt_text", f.title);
          await upload(`/campaigns/${c.slug}/media/`, form);
        }
        if (publish) {
          const result = await post<Campaign>(`/campaigns/${c.slug}/submit/`, { confirm_accuracy: true });
          invalidateCampaignListCache();
          const live = result.status === "published";
          toast(live ? "Your project is live on the website." : "Submitted. Our team will review it within 24–48 hours.", "ok");
          navigate(live ? `/campaign/${c.slug}` : `${basePath}/${c.slug}`);
          return;
        }
        toast("Draft saved. Only you can see it.", "ok");
      } catch (e) {
        // The draft already exists, so finish it in the editor instead of creating a second one.
        toast(`Saved as a draft, but not published: ${(e as Error).message}`, "err");
      }
      navigate(`${basePath}/${c.slug}`);
    } catch (e) {
      if (e instanceof ApiError && e.fields.slug && attempt < 2) return create(publish, attempt + 1);
      if (e instanceof ApiError) { setErr(e.fields); toast(e.message, "err"); } else toast((e as Error).message, "err");
    } finally { setBusy(false); }
  };
  return (
    <VerifiedOnly>
      <form className="grid max-w-3xl gap-5" onSubmit={(e) => { e.preventDefault(); void create(true); }}>
        <Card className="grid gap-4">
          <CardHead title="The basics" hint="You can change everything later, while the project is a draft." />
          <Field label="Project title"><input className={inputCls} value={f.title} onChange={set("title")} maxLength={200} required placeholder="Clean water for our school" />{err.title && <small className="text-xs text-[var(--accent-danger)]">{err.title}</small>}</Field>
          <Field label="One-sentence summary" hint="Shown on cards and search results."><textarea className={areaCls} rows={2} value={f.short_description} onChange={set("short_description")} maxLength={300} required />{err.short_description && <small className="text-xs text-[var(--accent-danger)]">{err.short_description}</small>}</Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Category"><select className={inputCls} value={f.category} onChange={set("category")}>{CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}</select></Field>
            <Field label="Funding goal (NPR)"><input className={inputCls} inputMode="decimal" value={f.goal_amount} onChange={set("goal_amount")} required placeholder="250000" />{err.goal_amount && <small className="text-xs text-[var(--accent-danger)]">{err.goal_amount}</small>}</Field>
          </div>
          <Field label="Who benefits?"><input className={inputCls} value={f.beneficiary_name} onChange={set("beneficiary_name")} required placeholder="120 students at Dolpa school" />{err.beneficiary_name && <small className="text-xs text-[var(--accent-danger)]">{err.beneficiary_name}</small>}</Field>
        </Card>
        <Card className="grid gap-3">
          <CardHead title="Cover photo" hint="Optional, but projects with a photo stand out. JPG, PNG or WebP." />
          {coverUrl && <img src={coverUrl} alt="Selected cover" className="max-h-64 w-full rounded-2xl object-cover" />}
          <div className="flex flex-wrap gap-3">
            <label className={`${ghost} cursor-pointer`}><ImagePlus size={16} /> {cover ? "Change photo" : "Choose photo"}<input type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={(e) => { setCover(e.target.files?.[0] || null); e.target.value = ""; }} /></label>
            {cover && <button type="button" className={ghost} onClick={() => setCover(null)}>Remove</button>}
          </div>
        </Card>
        <Card>
          <CardHead title="How will backers support you?" />
          <div className="grid gap-3 sm:grid-cols-2" role="radiogroup" aria-label="Funding type">
            {([["donation", Wallet, "Donation", "Backers support the plan. No rewards."], ["reward", Gift, "Rewards and pre-orders", "Backers choose a reward tier with a delivery date."]] as const).map(([k, Icon, t, d]) => (
              <button type="button" key={k} role="radio" aria-checked={f.campaign_model === k} onClick={() => setF({ ...f, campaign_model: k })} className={`flex gap-3 rounded-2xl border p-4 text-left transition-colors ${f.campaign_model === k ? "border-forest bg-mint" : "border-line bg-white hover:border-[#C9D0CA]"}`}>
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-white text-forest"><Icon size={16} /></span><span><b className="block text-sm text-ink">{t}</b><small className="text-xs text-mute">{d}</small></span>
              </button>
            ))}
          </div>
        </Card>
        <Card className="grid gap-3">
          <CardHead title="Your story" hint="Plain text. Blank lines make paragraphs. You can refine it later." />
          <textarea className={`${areaCls} min-h-[180px]`} value={f.story} onChange={set("story")} required placeholder="What are you doing, why does it matter, and how will the money be used?" />{err.story && <small className="text-xs text-[var(--accent-danger)]">{err.story}</small>}
        </Card>
        <div className="flex flex-wrap items-center gap-3"><button className={primary} disabled={busy || !f.title || !f.goal_amount || !f.story || !f.short_description || !f.beneficiary_name}>{busy ? "Working…" : "Publish project"}</button><button type="button" className={ghost} disabled={busy || !f.title || !f.goal_amount || !f.story || !f.short_description || !f.beneficiary_name} onClick={() => void create(false)}>Save as draft</button><Link to={basePath} className={ghost}>Cancel</Link><small className="text-xs text-mute">Publishing shows your project on the website right away. Drafts stay private.</small></div>
      </form>
    </VerifiedOnly>
  );
}

type Row = Record<string, string | boolean>;
type Col = [key: string, label: string, type: "text" | "number" | "date" | "month" | "area" | "check"];
function RowsEditor({ rows, setRows, cols, blank, label, disabled }: { rows: Row[]; setRows: (r: Row[]) => void; cols: Col[]; blank: Row; label: string; disabled?: boolean }) {
  const upd = (i: number, k: string, v: string | boolean) => setRows(rows.map((x, j) => (j === i ? { ...x, [k]: v } : x)));
  return (
    <div className="grid gap-3">
      <AnimatePresence initial={false}>
        {rows.map((r, i) => (
          <motion.div key={String(r.id || `n${i}`)} layout initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.2, ease: EASE }} className="grid gap-3 rounded-2xl border border-line bg-[var(--bg-surface-muted)] p-4 sm:grid-cols-2">
            {cols.map(([k, name, type]) => type === "area"
              ? <div key={k} className="sm:col-span-2"><Field label={name}><textarea className={areaCls} rows={2} value={String(r[k] ?? "")} disabled={disabled} onChange={(e) => upd(i, k, e.target.value)} /></Field></div>
              : type === "check"
                ? <label key={k} className="flex items-center gap-2 self-end pb-3 text-sm text-ink"><input type="checkbox" checked={!!r[k]} disabled={disabled} onChange={(e) => upd(i, k, e.target.checked)} /> {name}</label>
                : <Field key={k} label={name}><input className={inputCls} type={type} value={String(r[k] ?? "")} disabled={disabled} onChange={(e) => upd(i, k, e.target.value)} /></Field>)}
            <div className="sm:col-span-2"><button type="button" disabled={disabled} className="inline-flex items-center gap-1.5 text-xs font-semibold text-mute hover:text-[var(--accent-danger)]" onClick={() => setRows(rows.filter((_, j) => j !== i))}><Trash2 size={13} /> Remove</button></div>
          </motion.div>
        ))}
      </AnimatePresence>
      <div><button type="button" disabled={disabled} className={ghost} onClick={() => setRows([...rows, { ...blank }])}><Plus size={14} /> Add {label}</button></div>
    </div>
  );
}

type Evidence = { id: string; evidence_type: string; original_filename: string; status: string };
type StepKey = "basics" | "story" | "rewards" | "plan" | "media" | "evidence" | "updates" | "submit";
const STEP_META: Record<StepKey, [string, LucideIcon]> = { basics: ["Basics", PenLine], story: ["Story", BookOpen], rewards: ["Rewards", Gift], plan: ["Plan", ListChecks], media: ["Media", ImagePlus], evidence: ["Evidence", FileUp], updates: ["Updates", Megaphone], submit: ["Submit", Send] };

type Form = Record<string, string | boolean>;
const filled = (v: unknown) => String(v ?? "").trim() !== "";
const rowsReady = (rows: Row[], need: string[]) => rows.every((r) => need.every((k) => filled(r[k])));
const strip = (rows: Row[]) => rows.map(({ id, ...r }) => ({ ...(id ? { id } : {}), ...r, ...("due_date" in r ? { due_date: r.due_date || null } : {}) }));
function payload(f: Form, budget: Row[], miles: Row[], faqs: Row[], tiers: Row[]): Record<string, unknown> {
  const out: Record<string, unknown> = { ...f, deadline: f.deadline || null };
  if (!filled(f.title)) out.title = undefined;
  if (!(Number(f.goal_amount) > 0)) out.goal_amount = undefined;
  out.budget_items = rowsReady(budget, ["label", "amount"]) ? strip(budget) : undefined;
  out.milestones = rowsReady(miles, ["title", "description"]) ? strip(miles) : undefined;
  out.faqs = rowsReady(faqs, ["question", "answer"]) ? strip(faqs) : undefined;
  out.reward_tiers = f.campaign_model === "reward" && rowsReady(tiers, ["title", "amount"]) ? tiers.map(({ quantity_limit, id, ...r }) => ({ ...(id ? { id } : {}), ...r, quantity_limit: quantity_limit ? Number(quantity_limit) : null })) : undefined;
  return out;
}
const withIds = (saved?: { id?: string }[]) => (rows: Row[]) => rows.map((r, i) => (r.id || !saved?.[i]?.id ? r : { ...r, id: saved[i].id as string }));

export function ProjectEditor({ slug, basePath = "/dashboard/ideas", onTitle }: { slug: string; basePath?: string; onTitle?: (t: string, status: string) => void }) {
  const toast = useToast();
  const { data, loading, error, reload, setData } = useLoad(() => get<Campaign & { beneficiary_relationship?: string; beneficiary_consent?: boolean }>(`/campaigns/${slug}/studio/`), [slug]);
  const evidence = useLoad(async () => { const r = await get<Evidence[] | { results: Evidence[] }>(`/campaigns/${slug}/evidence/`); return Array.isArray(r) ? r : r.results || []; }, [slug]);
  const updates = useLoad(async () => { const r = await get<CampaignUpdate[] | { results: CampaignUpdate[] }>(`/campaigns/${slug}/updates/`); return Array.isArray(r) ? r : r.results || []; }, [slug]);
  const [step, setStep] = useState<StepKey>("basics");
  const [f, setF] = useState<Record<string, string | boolean>>({});
  const [budget, setBudget] = useState<Row[]>([]);
  const [miles, setMiles] = useState<Row[]>([]);
  const [faqs, setFaqs] = useState<Row[]>([]);
  const [tiers, setTiers] = useState<Row[]>([]);
  const [busy, setBusy] = useState(false);
  const [missing, setMissing] = useState<Record<string, string>>({});
  const [confirm, setConfirm] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [upd, setUpd] = useState({ title: "", body: "", pub: false });

  const auto = !!data && ["draft", "changes_requested", "rejected"].includes(data.status);
  const saver = useAutosave<NonNullable<typeof data>>(auto, `/campaigns/${slug}/studio/`, payload(f, budget, miles, faqs, tiers), (r) => {
    setBudget(withIds(r.budget_items)); setMiles(withIds(r.milestones)); setFaqs(withIds(r.faqs)); setTiers(withIds(r.reward_tiers));
  });
  const [blocked, setBlocked] = useState<string[]>([]);
  const [pending, setPending] = useState("");
  const [removing, setRemoving] = useState("");
  useEffect(() => {
    if (!data) return;
    onTitle?.(data.title || "Untitled project", data.status);
    setF({ title: data.title, short_description: data.short_description, story: data.story, category: data.category, location: data.location, beneficiary_name: data.beneficiary_name,
      beneficiary_relationship: data.beneficiary_relationship || "", goal_amount: data.goal_amount, deadline: data.deadline || "", beneficiary_consent: !!data.beneficiary_consent, campaign_model: data.campaign_model });
    setBudget(data.budget_items.map((b) => ({ id: b.id, label: b.label, amount: b.amount, details: b.details })));
    setMiles(data.milestones.map((m) => ({ id: m.id, title: m.title, due_date: m.due_date || "", description: m.description })));
    setFaqs(data.faqs.map((q) => ({ id: q.id, question: q.question, answer: q.answer })));
    setTiers((data.reward_tiers || []).map((t) => ({ id: t.id, title: t.title, amount: t.amount, quantity_limit: t.quantity_limit == null ? "" : String(t.quantity_limit), estimated_delivery: t.estimated_delivery || "", requires_shipping: !!t.requires_shipping, description: t.description || "" })));
    saver.reset(payload({ title: data.title, short_description: data.short_description, story: data.story, category: data.category, location: data.location, beneficiary_name: data.beneficiary_name,
      beneficiary_relationship: data.beneficiary_relationship || "", goal_amount: data.goal_amount, deadline: data.deadline || "", beneficiary_consent: !!data.beneficiary_consent, campaign_model: data.campaign_model },
      data.budget_items.map((b) => ({ id: b.id, label: b.label, amount: b.amount, details: b.details })),
      data.milestones.map((m) => ({ id: m.id, title: m.title, due_date: m.due_date || "", description: m.description })),
      data.faqs.map((q) => ({ id: q.id, question: q.question, answer: q.answer })),
      (data.reward_tiers || []).map((t) => ({ id: t.id, title: t.title, amount: t.amount, quantity_limit: t.quantity_limit == null ? "" : String(t.quantity_limit), estimated_delivery: t.estimated_delivery || "", requires_shipping: !!t.requires_shipping, description: t.description || "" }))));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data]);

  if (loading) return <div className="skeleton" style={{ height: 360 }} />;
  if (error || !data) return <Card><h3 className="m-0 text-base font-bold">Can't open this project</h3><p className="mb-3 mt-1 text-sm text-mute">{error?.message}</p><Link to={basePath} className={ghost}>Back to my projects</Link></Card>;

  const locked = LOCKED.includes(data.status);
  const instant = !!(data as { instant_publish?: boolean }).instant_publish;
  const live = PUBLIC.includes(data.status);
  const isReward = String(f.campaign_model) === "reward";
  const steps: StepKey[] = (["basics", "story", "rewards", "plan", "media", "evidence", "updates", "submit"] as StepKey[]).filter((s) => s !== "rewards" || isReward);
  const clean = (rows: Row[]) => rows.map(({ id, ...rest }) => ({ ...(id ? { id } : {}), ...Object.fromEntries(Object.entries(rest).map(([k, v]) => [k, v === "" && (k === "due_date") ? null : v])) }));
  const cleanTiers = () => tiers.map(({ id, quantity_limit, ...rest }) => ({ ...(id ? { id } : {}), ...rest, quantity_limit: quantity_limit === "" ? null : Number(quantity_limit) }));
  const save = async (payload: Record<string, unknown>, ok = "Saved.") => {
    setBusy(true);
    try { const r = await patch<typeof data>(`/campaigns/${slug}/studio/`, payload); toast(ok, "ok"); if (r && typeof r === "object" && "id" in r) setData(r); else reload(); }
    catch (e) { toast((e as Error).message, "err"); } finally { setBusy(false); }
  };
  const text = (k: string, label: string, type = "text", hint?: string) => (
    <Field label={label} hint={hint}><input className={inputCls} type={type} value={String(f[k] ?? "")} onChange={(e) => setF({ ...f, [k]: e.target.value })} disabled={locked} /></Field>
  );
  const gaps = (k: StepKey): string[] => {
    const need = (ok: boolean, label: string) => (ok ? [] : [label]);
    if (k === "basics") return [["title", "Title"], ["short_description", "Summary"], ["category", "Category"], ["location", "Location"], ["goal_amount", "Goal"], ["beneficiary_name", "Who benefits"]].flatMap(([key, label]) => need(filled(f[key]), label));
    if (k === "story") return need(filled(f.story), "Your story");
    if (k === "rewards") return need(tiers.length > 0 && rowsReady(tiers, ["title", "amount"]), "A reward with name and amount");
    if (k === "plan") return [...need(budget.length > 0 && rowsReady(budget, ["label", "amount"]), "Budget item and amount"), ...need(miles.length > 0 && rowsReady(miles, ["title", "description"]), "Milestone title and details"), ...need(rowsReady(faqs, ["question", "answer"]), "Question and answer")];
    if (k === "media") return need(!!data.media.length, "Cover image");
    return [];
  };
  const go = async (next: StepKey) => {
    if (auto) {
      const bad = steps.slice(0, steps.indexOf(next)).find((k) => gaps(k).length);
      if (bad) { setStep(bad); setBlocked(gaps(bad)); return; }
      if (!(await saver.flush())) return;
    }
    setBlocked([]); setStep(next);
  };
  const removeMedia = async (id: string) => {
    setRemoving(id);
    try { await del(`/campaigns/${slug}/media/${id}/`); toast("Image deleted.", "ok"); reload(); }
    catch (e) { toast((e as Error).message, "err"); } finally { setRemoving(""); }
  };
  const uploadFile = async (e: ChangeEvent<HTMLInputElement>, path: string, extra: Record<string, string>) => {
    const file = e.target.files?.[0]; e.target.value = "";
    if (!file) return;
    const form = new FormData(); form.append("file", file); Object.entries(extra).forEach(([k, v]) => form.append(k, v));
    setBusy(true);
    if (path.endsWith("/media/")) setPending(URL.createObjectURL(file));
    try { await upload(path, form); toast("Uploaded.", "ok"); reload(); evidence.reload(); } catch (x) { toast((x as Error).message, "err"); } finally { setBusy(false); setPending(""); }
  };
  const submit = async () => {
    setBusy(true); setMissing({});
    try { await post(`/campaigns/${slug}/submit/`, { confirm_accuracy: true }); invalidateCampaignListCache(); toast(instant ? "Your project is live on the website." : "Submitted for review.", "ok"); reload(); }
    catch (e) {
      if (e instanceof ApiError) {
        const sr = (e.data as { submission_requirements?: Record<string, string> })?.submission_requirements;
        setMissing(sr || e.fields);
        toast(sr ? "A few things are still missing." : e.message, "err");
      }
    } finally { setBusy(false); }
  };
  const publishProject = async () => {
    setPublishing(true);
    try {
      await post(`/campaigns/${slug}/publish/`, {});
      toast("Project published. Payments remain disabled.", "ok");
      reload();
    } catch (e) { toast((e as Error).message, "err"); }
    finally { setPublishing(false); }
  };
  const postUpdate = async () => {
    setBusy(true);
    try { await post(`/campaigns/${slug}/updates/`, { title: upd.title, body: upd.body, publish_publicly: upd.pub && PUBLIC.includes(data.status) }); setUpd({ title: "", body: "", pub: false }); toast("Update saved.", "ok"); updates.reload(); }
    catch (e) { toast((e as Error).message, "err"); } finally { setBusy(false); }
  };
  const covers = data.media.filter((m) => m.kind === "cover");
  const budgetTotal = data.budget_items.reduce((sum, row) => sum + Number(row.amount || 0), 0);
  const hasBeneficiaryEvidence = (evidence.data || []).some((item) =>
    ["beneficiary_authority", "beneficiary_consent"].includes(item.evidence_type) && ["pending", "verified"].includes(item.status),
  );
  const checks: Array<[string, boolean]> = [
    ["Title and summary", !!data.title?.trim() && !!data.short_description?.trim()],
    ["Story", !!data.story?.trim()],
    ["Positive funding goal", Number(data.goal_amount) > 0],
    ["Beneficiary and relationship", !!data.beneficiary_name?.trim() && !!data.beneficiary_relationship?.trim()],
    ["Cover image", covers.length > 0],
    ["Budget line(s) within goal", data.budget_items.length > 0 && budgetTotal <= Number(data.goal_amount)],
    ["Milestone(s)", data.milestones.length > 0],
    ...(isReward ? [["Active reward tier(s)", (data.reward_tiers || []).some((tier) => tier.is_active)] as [string, boolean]] : []),
    ["Beneficiary consent", !!data.beneficiary_consent],
    ["Private beneficiary evidence", hasBeneficiaryEvidence],
  ];
  const done = checks.filter(([, ok]) => ok).length;

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <Pill tone={statusTone(data.status)}>{data.status.replace(/_/g, " ")}</Pill>
        <span className="text-sm text-mute tabular-nums">{done} of {checks.length} complete</span>
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-[var(--accent-mint-soft)]" role="progressbar" aria-label="Readiness" aria-valuemin={0} aria-valuemax={checks.length} aria-valuenow={done}><motion.div className="h-full rounded-full bg-forest" initial={false} animate={{ width: `${(done / checks.length) * 100}%` }} transition={{ duration: 0.5, ease: EASE }} /></div>
        {PUBLIC.includes(data.status) && <Link to={`/campaign/${data.slug}`} className="ml-auto inline-flex items-center gap-1.5 text-sm font-semibold text-forest"><Eye size={14} /> View public page</Link>}
        {data.status === "approved" && <div className="w-full rounded-2xl border border-line bg-[var(--accent-mint-soft)] p-4"><b className="block text-sm text-ink">Your project has been approved.</b><p className="mb-3 mt-1 text-sm text-mute">It can be published once any remaining verification is complete. Payment collection remains disabled.</p><button type="button" className={primary} disabled={publishing} onClick={publishProject}>{publishing ? "Publishing…" : "Publish project"}</button></div>}
      </div>
      <nav className="flex gap-1 overflow-x-auto rounded-full border border-line bg-white p-1" aria-label="Project steps">
        {steps.map((s) => { const [name, Icon] = STEP_META[s], on = step === s; return (
          <button key={s} type="button" onClick={() => void go(s)} aria-current={on ? "step" : undefined} className={`relative inline-flex shrink-0 items-center gap-2 rounded-full px-4 py-2 text-sm font-semibold ${on ? "text-white" : "text-mute hover:text-ink"}`}>
            {on && <motion.span layoutId="editor-step" className="absolute inset-0 rounded-full bg-charcoal" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
            <Icon size={15} className="relative z-10" /><span className="relative z-10">{steps.indexOf(s) + 1}. {name}</span>
          </button>); })}
      </nav>
      {data.status !== "published" && (data as { review_note?: string }).review_note && <div className="notice"><b>Reviewer note:</b> {(data as { review_note?: string }).review_note}</div>}
      {locked && <div className="rounded-2xl border border-line bg-[var(--accent-amber-soft)] px-4 py-3 text-sm text-ink">This project is {data.status.replace(/_/g, " ")}, so editing is locked. Reviews usually take 24–48 hours. You can still post updates.</div>}
      <AnimatePresence mode="wait" initial={false}>
        <motion.div key={step} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.22, ease: EASE }}>
          <Card className="grid max-w-4xl gap-4">
            {blocked.length > 0 && gaps(step).length > 0 && <div className="notice err" role="alert">Please complete: {gaps(step).join(", ")}</div>}
            {step === "basics" && (<>
              <CardHead title="Basics" />
              {text("title", "Title")}
              <Field label="Summary"><textarea className={areaCls} rows={2} value={String(f.short_description ?? "")} onChange={(e) => setF({ ...f, short_description: e.target.value })} disabled={locked} maxLength={300} /></Field>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Category"><select className={inputCls} value={String(f.category ?? "")} onChange={(e) => setF({ ...f, category: e.target.value })} disabled={locked}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></Field>
                <Field label="Funding type"><select className={inputCls} value={String(f.campaign_model)} onChange={(e) => setF({ ...f, campaign_model: e.target.value })} disabled={locked}><option value="donation">Donation</option><option value="reward">Rewards and pre-orders</option></select></Field>
                {text("location", "Location (district / town)")}{text("goal_amount", "Goal (NPR)")}
                {text("beneficiary_name", "Who benefits?")}{text("beneficiary_relationship", "Your relationship to them")}
                {text("deadline", "Deadline", "date")}
              </div>
              <label className="flex items-center gap-2 text-sm text-ink"><input type="checkbox" checked={!!f.beneficiary_consent} onChange={(e) => setF({ ...f, beneficiary_consent: e.target.checked })} disabled={locked} /> The beneficiary has agreed to share their information.</label>
              {!auto && <div><button className={primary} disabled={busy || locked} onClick={() => save({ title: f.title, short_description: f.short_description, category: f.category, location: f.location, beneficiary_name: f.beneficiary_name, beneficiary_relationship: f.beneficiary_relationship, goal_amount: f.goal_amount, deadline: f.deadline || null, beneficiary_consent: f.beneficiary_consent, campaign_model: f.campaign_model })}>Save basics</button></div>}
            </>)}
            {step === "story" && (<>
              <CardHead title="Your story" hint="Plain text. Blank lines make paragraphs; **bold** and - lists are supported." />
              <textarea className={`${areaCls} min-h-[320px]`} value={String(f.story ?? "")} onChange={(e) => setF({ ...f, story: e.target.value })} disabled={locked} aria-label="Your story" />
              {!auto && <div><button className={primary} disabled={busy || locked} onClick={() => save({ story: f.story })}>Save story</button></div>}
            </>)}
            {step === "rewards" && (<>
              <CardHead title="Reward tiers" hint="Each tier has a price, an optional limit and an estimated delivery month. Tiers that already have pledges can't have their terms changed." />
              <RowsEditor rows={tiers} setRows={setTiers} label="reward tier" disabled={locked} blank={{ title: "", amount: "", quantity_limit: "", estimated_delivery: "", requires_shipping: false, description: "" }}
                cols={[["title", "Reward name", "text"], ["amount", "Pledge amount (NPR)", "number"], ["quantity_limit", "Limit (blank = unlimited)", "number"], ["estimated_delivery", "Estimated delivery", "month"], ["requires_shipping", "Needs shipping", "check"], ["description", "What backers get", "area"]]} />
              {!auto && <div><button className={primary} disabled={busy || locked} onClick={() => save({ reward_tiers: cleanTiers() }, "Rewards saved.")}>Save rewards</button></div>}
            </>)}
            {step === "plan" && (<>
              <CardHead title="Budget" hint="The budget can't add up to more than your goal." />
              <RowsEditor rows={budget} setRows={setBudget} label="budget line" disabled={locked} blank={{ label: "", amount: "", details: "" }} cols={[["label", "Item", "text"], ["amount", "Amount (NPR)", "number"], ["details", "Details", "area"]]} />
              <CardHead title="Milestones" />
              <RowsEditor rows={miles} setRows={setMiles} label="milestone" disabled={locked} blank={{ title: "", due_date: "", description: "" }} cols={[["title", "Milestone", "text"], ["due_date", "Due date", "date"], ["description", "Details", "area"]]} />
              <CardHead title="Questions and answers" />
              <RowsEditor rows={faqs} setRows={setFaqs} label="question" disabled={locked} blank={{ question: "", answer: "" }} cols={[["question", "Question", "text"], ["answer", "Answer", "area"]]} />
              {!auto && <div><button className={primary} disabled={busy || locked} onClick={() => save({ budget_items: clean(budget), milestones: clean(miles), faqs: clean(faqs) }, "Plan saved.")}>Save plan</button></div>}
            </>)}
            {step === "media" && (<>
              <CardHead title="Media" hint="A cover image is required. JPEG, PNG or WebP." />
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                <AnimatePresence>
                  {data.media.map((m) => (
                    <motion.figure key={m.id} layout initial={{ opacity: 0, scale: 0.92 }} animate={{ opacity: removing === m.id ? 0.4 : 1, scale: 1 }} exit={{ opacity: 0, scale: 0.92 }} className="relative m-0 overflow-hidden rounded-2xl border border-line">
                      {m.mime_type.startsWith("image") && m.file_url ? <img src={mediaUrl(m.file_url)} alt={m.alt_text} className="aspect-[4/3] w-full object-cover" /> : <p className="m-0 grid aspect-[4/3] place-items-center p-2 text-xs">{m.original_filename}</p>}
                      {!locked && <button type="button" disabled={!!removing} onClick={() => { if (window.confirm("Delete this file?")) void removeMedia(m.id); }} aria-label={`Delete ${m.original_filename}`} className="absolute right-2 top-2 grid h-8 w-8 place-items-center rounded-full border border-line bg-white text-ink">✕</button>}
                    </motion.figure>
                  ))}
                </AnimatePresence>
                {pending && <div className="relative overflow-hidden rounded-2xl border border-line" role="status"><img src={pending} alt="" className="aspect-[4/3] w-full object-cover opacity-50" /><span className="absolute inset-0 grid place-items-center"><span className="spin" /></span></div>}
              </div>
              <div className="flex flex-wrap gap-3">
                <label className={`${ghost} cursor-pointer`}><ImagePlus size={16} /> {covers.length ? "Replace cover" : "Upload cover image"}<input type="file" accept="image/jpeg,image/png,image/webp" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/media/`, { kind: "cover", alt_text: String(f.title || "") })} /></label>
                <label className={`${ghost} cursor-pointer`}><ImagePlus size={16} /> Add gallery image<input type="file" accept="image/jpeg,image/png,image/webp" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/media/`, { kind: "gallery" })} /></label>
              </div>
            </>)}
            {step === "evidence" && (<>
              <CardHead title="Private evidence" hint="Documents that show the beneficiary agreed or authorised you. Only you and assigned reviewers can open them. PDF or image." />
              {evidence.data?.map((d) => <div key={d.id} className="flex items-center justify-between gap-3 rounded-2xl border border-line p-3"><span className="min-w-0"><b className="block truncate text-sm text-ink">{d.original_filename}</b><small className="text-xs capitalize text-mute">{d.evidence_type.replace(/_/g, " ")}</small></span><Pill tone={d.status === "verified" ? "good" : "warn"}>{d.status}</Pill></div>)}
              <div className="flex flex-wrap gap-3">
                <label className={`${ghost} cursor-pointer`}><FileUp size={16} /> Upload beneficiary consent<input type="file" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/evidence/`, { evidence_type: "beneficiary_consent" })} /></label>
                <label className={`${ghost} cursor-pointer`}><FileUp size={16} /> Upload beneficiary authority<input type="file" hidden disabled={busy || locked} onChange={(e) => uploadFile(e, `/campaigns/${slug}/evidence/`, { evidence_type: "beneficiary_authority" })} /></label>
              </div>
            </>)}
            {step === "updates" && (<>
              <CardHead title="Project updates" hint={PUBLIC.includes(data.status) ? "Followers are notified when you publish an update." : "Updates stay private drafts until the project is live."} />
              <div className="grid gap-3 rounded-2xl border border-line bg-[var(--bg-surface-muted)] p-4">
                <Field label="Title"><input className={inputCls} value={upd.title} onChange={(e) => setUpd({ ...upd, title: e.target.value })} maxLength={180} /></Field>
                <Field label="What happened?"><textarea className={areaCls} rows={4} value={upd.body} onChange={(e) => setUpd({ ...upd, body: e.target.value })} maxLength={12000} /></Field>
                <label className="flex items-center gap-2 text-sm text-ink"><input type="checkbox" checked={upd.pub} disabled={!PUBLIC.includes(data.status)} onChange={(e) => setUpd({ ...upd, pub: e.target.checked })} /> Publish to followers now</label>
                <div><button className={primary} disabled={busy || !upd.title.trim() || !upd.body.trim()} onClick={postUpdate}>{upd.pub ? "Publish update" : "Save draft"}</button></div>
              </div>
              {updates.data?.length === 0 && <p className="m-0 text-sm text-mute">No updates yet.</p>}
              {updates.data?.map((u) => (
                <div key={u.id} className="rounded-2xl border border-line p-4">
                  <div className="flex items-center justify-between gap-3"><b className="text-sm text-ink">{u.title}</b><Pill tone={u.is_public ? "good" : "plain"}>{u.is_public ? "Public" : "Draft"}</Pill></div>
                  <p className="m-0 mt-1 line-clamp-3 whitespace-pre-line text-sm text-mute">{u.body}</p>
                  <div className="mt-3 flex gap-2">
                    {!u.is_public && PUBLIC.includes(data.status) && <button className={ghost} onClick={async () => { try { await patch(`/campaigns/${slug}/updates/${u.id}/`, { publish_publicly: true }); toast("Published.", "ok"); updates.reload(); } catch (e) { toast((e as Error).message, "err"); } }}>Publish</button>}
                    <button className={ghost} onClick={async () => { try { await del(`/campaigns/${slug}/updates/${u.id}/`); toast("Deleted.", "ok"); updates.reload(); } catch (e) { toast((e as Error).message, "err"); } }}>Delete</button>
                  </div>
                </div>
              ))}
            </>)}
            {step === "submit" && (<>
              <CardHead title={live ? "Your project is live" : instant ? "Ready to publish?" : "Ready for review?"} hint={live ? "Changes you save appear on the website." : instant ? "Only the basics and story are required. The other items make your page stronger." : "Our team checks that your idea is genuine before it is published, usually within 24–48 hours."} />
              <ul className="m-0 grid list-none gap-2 p-0">{checks.map(([l, ok]) => <li key={l} className={`flex items-center gap-2.5 text-sm ${ok ? "text-ink" : "text-mute"}`}><span className={`grid h-5 w-5 place-items-center rounded-full ${ok ? "bg-forest text-white" : "border border-line"}`}>{ok && <Check size={12} />}</span>{l}</li>)}</ul>
              {Object.keys(missing).length > 0 && <div className="rounded-2xl bg-[var(--accent-danger-soft)] p-4 text-sm text-[var(--accent-danger)]">{Object.entries(missing).map(([k, v]) => <p key={k} className="m-0"><b>{k.replace(/_/g, " ")}:</b> {v}</p>)}</div>}
              <label className="flex items-center gap-2 text-sm text-ink"><input type="checkbox" checked={confirm} onChange={(e) => setConfirm(e.target.checked)} disabled={locked} /> I confirm the information is accurate.</label>
              <div><button className={primary} disabled={busy || locked || live || !confirm || (!instant && done !== checks.length)} onClick={submit}><Send size={15} /> {live ? "Published" : instant ? "Publish project" : "Submit for review"}</button></div>
            </>)}
            <div className="flex flex-wrap items-center gap-3 border-t border-line pt-4">
              {steps.indexOf(step) > 0 && <button type="button" className={ghost} onClick={() => void go(steps[steps.indexOf(step) - 1])}>Back</button>}
              <span className="text-xs text-mute" aria-live="polite">{!auto ? "" : saver.state === "saving" ? "Saving…" : saver.state === "saved" ? "All changes saved ✓" : saver.state === "error" ? `Not saved: ${saver.error}` : "Saves automatically"}</span>
              {steps.indexOf(step) < steps.length - 1 && <button type="button" className={`${primary} ml-auto`} onClick={() => void go(steps[steps.indexOf(step) + 1])}>Next</button>}
            </div>
          </Card>
          {(() => { const i = steps.indexOf(step), prev = steps[i - 1], next = steps[i + 1]; return (
            <div className="sticky bottom-3 z-10 mt-4 flex items-center justify-between gap-3 rounded-full border border-line bg-white/90 px-3 py-2 shadow-sm backdrop-blur">
              <button type="button" className="inline-flex h-10 items-center rounded-full px-4 text-sm font-semibold text-mute hover:text-ink disabled:opacity-40" disabled={!prev} onClick={() => { prev && setStep(prev); window.scrollTo({ top: 0, behavior: "smooth" }); }}>← Back</button>
              <span className="text-xs text-mute tabular-nums">Step {i + 1} of {steps.length} · {STEP_META[step][0]}</span>
              <button type="button" className={primary} disabled={!next} onClick={() => { next && setStep(next); window.scrollTo({ top: 0, behavior: "smooth" }); }}>Next →</button>
            </div>); })()}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
