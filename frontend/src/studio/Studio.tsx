import { AnimatePresence, motion, Reorder } from "framer-motion";
import { Archive, ArrowLeft, BookOpen, Check, ClipboardCheck, FileText, GripVertical, History, ImageIcon, LayoutDashboard, Plus, Send, Settings2, ShieldCheck, Trash2, Upload } from "lucide-react";
import { ChangeEvent, DragEvent, ReactNode, useEffect, useMemo, useState } from "react";
import { Blocks, RichText } from "../components/Blocks";
import { useToast } from "../components/Toast";
import { ApiError, get, mediaUrl, post } from "../lib/api";
import { Asset, Block, BLOCK_LABELS, Entry, Kind, manage, newBlock, Status } from "../lib/cms";
import { dateLabel, slugify } from "../lib/format";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";
import { Logo } from "../components/Nav";

const SECTIONS = [
  ["overview", "Overview", LayoutDashboard], ["pages", "Pages", FileText], ["journal", "Journal", BookOpen],
  ["media", "Media", ImageIcon], ["review", "Review queue", ClipboardCheck], ["ops", "Operations", ShieldCheck],
] as const;
const kindOf = (s: string): Kind => (s === "journal" ? "articles" : "pages");
const STATUS_TONE: Record<string, string> = { draft: "warn", in_review: "info", published: "ok", archived: "muted" };

function Shell({ section, children }: { section: string; children: ReactNode }) {
  const { user, logout } = useSession();
  return (
    <div className="studio">
      <aside className="studio-side">
        <div className="studio-logo"><Logo /></div>
        <nav>{SECTIONS.map(([k, label, Icon]) => (
          <Link key={k} to={`/studio/${k}`} className={section === k ? "on" : ""}>
            {section === k && <motion.i layoutId="studio-ink" className="studio-ink" />}<Icon size={16} /> {label}
          </Link>))}
        </nav>
        <div className="studio-foot">
          <p className="mono muted">{user?.display_name || user?.email}</p>
          <button className="btn btn-sm btn-ghost" onClick={() => void logout().then(() => navigate("/"))}>Sign out</button>
        </div>
      </aside>
      <section className="studio-main">{children}</section>
    </div>
  );
}

/* ───────── overview ───────── */
function Overview({ can }: { can: { can_edit: boolean; can_publish: boolean } }) {
  const pages = useLoad(() => manage.list("pages"), []);
  const arts = useLoad(() => manage.list("articles"), []);
  const all = [...(pages.data?.results || []), ...(arts.data?.results || [])];
  const count = (s: Status) => all.filter((e) => e.status === s).length;
  const recent = [...all].sort((a, b) => b.updated_at.localeCompare(a.updated_at)).slice(0, 6);
  return (
    <div className="stack">
      <h1 className="h2">Content Studio</h1>
      <p className="muted">You can {can.can_publish ? "edit and publish" : "edit and submit for review"}. {can.can_publish ? "" : "Publishing needs an administrator."}</p>
      <div className="stat-tiles">
        {(["draft", "in_review", "published", "archived"] as Status[]).map((s, i) => (
          <motion.div key={s} className="panel tile" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.06 }}>
            <span className="mono muted">{s.replace("_", " ")}</span><b>{count(s)}</b></motion.div>))}
      </div>
      <div className="panel stack"><h3 className="h3">Recently edited</h3>
        {recent.length === 0 && <p className="muted">Nothing yet. Create a page or a journal article.</p>}
        {recent.map((e) => <Link key={e.id} className="row" to={`/studio/${e.kind === "page" ? "pages" : "journal"}/${e.id}`}><span><b>{e.title}</b><small className="mono muted"> /{e.slug} · {dateLabel(e.updated_at)}</small></span><span className={`badge ${STATUS_TONE[e.status]}`}>{e.status.replace("_", " ")}</span></Link>)}
      </div>
    </div>
  );
}

/* ───────── list ───────── */
function EntryList({ section }: { section: string }) {
  const kind = kindOf(section); const toast = useToast();
  const { data, loading, error, reload } = useLoad(() => manage.list(kind), [kind]);
  const [open, setOpen] = useState(false); const [title, setTitle] = useState(""); const [slug, setSlug] = useState("");
  const create = async () => {
    try { const e = await manage.create(kind, { title, slug: slug || slugify(title), ...(kind === "pages" ? { blocks: [] } : { body: "" }) } as Partial<Entry>); navigate(`/studio/${section}/${e.id}`); }
    catch (x) { toast(x instanceof ApiError && Object.keys(x.fields).length ? Object.values(x.fields).join(" ") : (x as Error).message, "err"); }
  };
  return (
    <div className="stack">
      <div className="row-inline between"><h1 className="h2">{kind === "pages" ? "Pages" : "Journal"}</h1><button className="btn btn-primary" onClick={() => setOpen(!open)}><Plus size={14} /> New {kind === "pages" ? "page" : "article"}</button></div>
      {kind === "pages" && <p className="muted">The page with slug <code>home</code> replaces the homepage's process section. Other pages are served at <code>#/p/slug</code>.</p>}
      <AnimatePresence>{open && (
        <motion.form className="panel stack" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} onSubmit={(e) => { e.preventDefault(); void create(); }}>
          <label className="field"><input placeholder=" " value={title} onChange={(e) => { setTitle(e.target.value); if (!slug) setSlug(""); }} required /><span>Title</span></label>
          <label className="field"><input placeholder=" " value={slug || slugify(title)} onChange={(e) => setSlug(slugify(e.target.value))} /><span>Slug</span></label>
          <button className="btn btn-primary" disabled={!title}>Create draft</button>
        </motion.form>)}</AnimatePresence>
      {loading && <div className="skeleton" style={{ height: 160 }} />}
      {error && <div className="notice err">{error.message}</div>}
      {data?.results.map((e) => (
        <div key={e.id} className="panel row">
          <Link to={`/studio/${section}/${e.id}`}><b>{e.title}</b><small className="mono muted"> /{e.slug} · v{e.version} · {dateLabel(e.updated_at)}</small></Link>
          <span className={`badge ${STATUS_TONE[e.status]}`}>{e.status.replace("_", " ")}</span>
          {e.status === "draft" && <button className="btn btn-sm btn-ghost" aria-label="Delete" onClick={async () => { if (!confirm(`Delete "${e.title}"?`)) return; try { await manage.remove(kind, e.id); reload(); } catch (x) { toast((x as Error).message, "err"); } }}><Trash2 size={13} /></button>}
        </div>))}
      {data?.results.length === 0 && <div className="panel empty"><p className="muted">No entries yet.</p></div>}
    </div>
  );
}

/* ───────── media ───────── */
function useUploader(onDone: () => void) {
  const toast = useToast(); const [busy, setBusy] = useState(false);
  const run = async (files: FileList | File[]) => {
    setBusy(true);
    for (const f of Array.from(files)) {
      try { await manage.uploadMedia(f, f.name.replace(/\.[^.]+$/, ""), ""); } catch (x) { toast(`${f.name}: ${(x as Error).message}`, "err"); }
    }
    setBusy(false); onDone();
  };
  return { busy, run };
}

function MediaGrid({ pick, onPick }: { pick?: boolean; onPick?: (a: Asset) => void }) {
  const toast = useToast();
  const { data, loading, reload } = useLoad(() => manage.media(), []);
  const up = useUploader(reload); const [over, setOver] = useState(false);
  const drop = (e: DragEvent) => { e.preventDefault(); setOver(false); if (e.dataTransfer.files.length) void up.run(e.dataTransfer.files); };
  return (
    <div className="stack">
      <label className={`dropzone big ${over ? "over" : ""}`} onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={drop}>
        <Upload size={19} /> {up.busy ? "Uploading…" : "Drop images here or click to browse"}
        <input type="file" hidden multiple accept="image/jpeg,image/png,image/webp" onChange={(e: ChangeEvent<HTMLInputElement>) => e.target.files && void up.run(e.target.files)} />
      </label>
      {loading && <div className="skeleton" style={{ height: 120 }} />}
      <div className="media-library">
        {data?.results.map((a) => (
          <motion.figure key={a.id} layout className="media-card" whileHover={{ y: -4 }}>
            <button onClick={() => onPick?.(a)} disabled={!pick}><img src={mediaUrl(a.url)} alt={a.alt_text} loading="lazy" /></button>
            <figcaption><b>{a.title}</b>
              <input aria-label="Alt text" placeholder="Alt text (describe the image)" defaultValue={a.alt_text} onBlur={async (e) => { if (e.target.value !== a.alt_text) try { await manage.updateMedia(a.id, { alt_text: e.target.value }); toast("Alt text saved.", "ok"); } catch (x) { toast((x as Error).message, "err"); } }} />
              {!pick && <button className="btn btn-sm btn-ghost" onClick={async () => { if (!confirm("Delete this image?")) return; try { await manage.removeMedia(a.id); reload(); } catch (x) { toast((x as Error).message, "err"); } }}><Trash2 size={12} /></button>}
            </figcaption>
          </motion.figure>))}
      </div>
      {data?.results.length === 0 && <p className="muted">The library is empty.</p>}
    </div>
  );
}

function Picker({ onPick, onClose }: { onPick: (a: Asset) => void; onClose: () => void }) {
  return (
    <motion.div className="modal-back" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
      <motion.div className="modal panel" initial={{ y: 30, scale: 0.97 }} animate={{ y: 0, scale: 1 }} onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Choose image">
        <div className="row-inline between"><h3 className="h3">Choose an image</h3><button className="btn btn-sm" onClick={onClose}>Close</button></div>
        <MediaGrid pick onPick={(a) => { onPick(a); onClose(); }} />
      </motion.div>
    </motion.div>
  );
}

/* ───────── block form ───────── */
type Item = Record<string, string>;
function ItemsField({ items, onChange, fields, label }: { items: Item[]; onChange: (i: Item[]) => void; fields: [string, string][]; label: string }) {
  return (
    <div className="stack tight">
      {items.map((it, i) => (
        <div key={i} className="sub-item">
          {fields.map(([k, n]) => <label className="field" key={k}><input placeholder=" " value={it[k] || ""} onChange={(e) => onChange(items.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)))} /><span>{n}</span></label>)}
          <button className="btn btn-sm btn-ghost" aria-label="Remove" onClick={() => onChange(items.filter((_, j) => j !== i))}><Trash2 size={12} /></button>
        </div>))}
      <button className="btn btn-sm" onClick={() => onChange([...items, Object.fromEntries(fields.map(([k]) => [k, ""]))])}><Plus size={12} /> Add {label}</button>
    </div>
  );
}

function BlockForm({ block, set, pickImage }: { block: Block; set: (b: Block) => void; pickImage: () => void }) {
  const str = (k: string, label: string, area = false) => (
    <label className="field">{area ? <textarea placeholder=" " value={String(block[k] ?? "")} onChange={(e) => set({ ...block, [k]: e.target.value })} /> : <input placeholder=" " value={String(block[k] ?? "")} onChange={(e) => set({ ...block, [k]: e.target.value })} />}<span>{label}</span></label>);
  const items = (block.items as Item[]) || [];
  switch (block.type) {
    case "hero": return <>{str("eyebrow", "Eyebrow")}{str("title", "Title")}{str("subtitle", "Subtitle", true)}{str("cta_label", "Button label")}{str("cta_href", "Button link (/…, #/… or https://…)")}</>;
    case "text": return <>{str("heading", "Heading")}{str("body", "Body", true)}</>;
    case "stats": return <>{str("heading", "Heading")}<ItemsField label="number" items={items} fields={[["value", "Value"], ["label", "Label"]]} onChange={(i) => set({ ...block, items: i })} /></>;
    case "features": return <>{str("heading", "Heading")}<ItemsField label="feature" items={items} fields={[["title", "Title"], ["text", "Text"], ["icon", "Icon"]]} onChange={(i) => set({ ...block, items: i })} /></>;
    case "quote": return <>{str("text", "Quote", true)}{str("author", "Author")}{str("role", "Role")}</>;
    case "cta": return <>{str("title", "Title")}{str("text", "Text", true)}{str("label", "Button label")}{str("href", "Button link")}</>;
    case "faq": return <>{str("heading", "Heading")}<ItemsField label="question" items={items} fields={[["q", "Question"], ["a", "Answer"]]} onChange={(i) => set({ ...block, items: i })} /></>;
    default: return <><button className="btn" onClick={pickImage}><ImageIcon size={14} /> {block.media_id ? "Change image" : "Choose image"}</button>{block.media_id ? <p className="mono muted">{String(block.media_id)}</p> : null}{str("caption", "Caption")}</>;
  }
}

/* ───────── editor ───────── */
const NEXT: Record<Status, Status[]> = { draft: ["in_review", "published", "archived"], in_review: ["draft", "published"], published: ["draft", "archived"], archived: ["draft"] };
const VERB: Record<Status, string> = { draft: "Back to draft", in_review: "Submit for review", published: "Publish", archived: "Archive" };

function Editor({ section, id, can }: { section: string; id: string; can: { can_edit: boolean; can_publish: boolean } }) {
  const kind = kindOf(section); const toast = useToast();
  const { data, loading, error, reload } = useLoad(() => manage.get(kind, id), [kind, id]);
  const revs = useLoad(() => manage.revisions(kind, id), [kind, id]);
  const [e, setE] = useState<Entry | null>(null);
  const [dirty, setDirty] = useState(false); const [saving, setSaving] = useState(false);
  const [panel, setPanel] = useState<"settings" | "history" | null>(null);
  const [picker, setPicker] = useState<null | ((a: Asset) => void)>(null);
  const [openId, setOpenId] = useState<string | null>(null);
  const [mode, setMode] = useState<"edit" | "preview">("edit");

  useEffect(() => { if (data) { setE({ ...data, blocks: (data.blocks || []).map((b) => ({ ...b, id: b.id || crypto.randomUUID() })) }); setDirty(false); } }, [data]);
  useEffect(() => { if (!dirty) return; const h = (ev: BeforeUnloadEvent) => { ev.preventDefault(); }; window.addEventListener("beforeunload", h); return () => window.removeEventListener("beforeunload", h); }, [dirty]);

  if (loading && !e) return <div className="skeleton" style={{ height: 400 }} />;
  if (error || !e) return <div className="notice err">{error?.message || "Not found."}</div>;
  const live = e.status === "published";
  const readOnly = !can.can_edit || (live && !can.can_publish) || e.status === "archived";
  const patchE = (p: Partial<Entry>) => { setE({ ...e, ...p }); setDirty(true); };

  const save = async (note = "") => {
    setSaving(true);
    try {
      const payload: Record<string, unknown> = { title: e.title, summary: e.summary, category: e.category, tags: e.tags, cover_id: e.cover_id, seo_title: e.seo_title, seo_description: e.seo_description, revision_note: note };
      if (!live) payload.slug = e.slug;
      if (kind === "pages") payload.blocks = e.blocks; else payload.body = e.body;
      const saved = await manage.update(kind, id, payload as Partial<Entry>);
      setE({ ...saved, blocks: saved.blocks || [] }); setDirty(false); toast("Saved.", "ok"); revs.reload();
      return true;
    } catch (x) { toast(x instanceof ApiError && Object.keys(x.fields).length ? Object.entries(x.fields).map(([k, v]) => `${k}: ${v}`).join(" · ") : (x as Error).message, "err"); return false; }
    finally { setSaving(false); }
  };
  const go = async (to: Status) => {
    if (dirty && !(await save("Before status change"))) return;
    try { await manage.transition(kind, id, to); toast(`Now ${to.replace("_", " ")}.`, "ok"); reload(); revs.reload(); } catch (x) { toast((x as Error).message, "err"); }
  };
  const setBlock = (b: Block) => patchE({ blocks: e.blocks.map((x) => (x.id === b.id ? b : x)) });
  const allowed = NEXT[e.status].filter((s) => s !== "published" || can.can_publish);

  return (
    <div className="stack editor-studio">
      <div className="editor-bar">
        <Link to={`/studio/${section}`} className="btn btn-sm btn-ghost"><ArrowLeft size={14} /> {kind === "pages" ? "Pages" : "Journal"}</Link>
        <input className="title-input" value={e.title} onChange={(ev) => patchE({ title: ev.target.value })} readOnly={readOnly} aria-label="Title" />
        <span className={`badge ${STATUS_TONE[e.status]}`}>{e.status.replace("_", " ")}</span>
        <span className="mono muted">v{e.version}{dirty ? " · unsaved" : ""}</span>
        <div className="seg"><button className={mode === "edit" ? "on" : ""} onClick={() => setMode("edit")}>Edit</button><button className={mode === "preview" ? "on" : ""} onClick={() => setMode("preview")}>Preview</button></div>
        <button className="btn btn-sm" onClick={() => setPanel(panel === "settings" ? null : "settings")}><Settings2 size={13} /> Settings</button>
        <button className="btn btn-sm" onClick={() => setPanel(panel === "history" ? null : "history")}><History size={13} /> History</button>
        <button className="btn btn-sm btn-primary" disabled={!dirty || saving || readOnly} onClick={() => void save()}>{saving ? "Saving…" : "Save"}</button>
        {allowed.map((s) => <button key={s} className="btn btn-sm" onClick={() => void go(s)}>{s === "published" ? <Send size={12} /> : s === "archived" ? <Archive size={12} /> : <Check size={12} />} {VERB[s]}</button>)}
      </div>
      {readOnly && <div className="notice">{!can.can_edit ? "You don't have edit rights." : e.status === "archived" ? "Archived entries are read-only. Move it back to draft to edit." : "Live content can be changed by administrators only. Move it back to draft or ask an administrator."}</div>}
      <div className={`editor-cols ${panel ? "with-panel" : ""}`}>
        <div className="editor-canvas">
          {mode === "preview" ? (
            <div className="preview-frame">{kind === "pages" ? <Blocks blocks={e.blocks} /> : <article className="narrow"><h1 className="h1">{e.title}</h1><p className="lead">{e.summary}</p><RichText text={e.body} /></article>}</div>
          ) : kind === "pages" ? (
            <>
              <Reorder.Group axis="y" values={e.blocks} onReorder={(b) => patchE({ blocks: b })} className="block-list">
                {e.blocks.map((b) => (
                  <Reorder.Item key={b.id} value={b} className="block-item panel" dragListener={!readOnly}>
                    <div className="block-head"><GripVertical size={14} className="grip" /><b>{BLOCK_LABELS[b.type] || b.type}</b>
                      <button className="btn btn-sm btn-ghost" onClick={() => setOpenId(openId === b.id ? null : (b.id as string))}>{openId === b.id ? "Close" : "Edit"}</button>
                      {!readOnly && <button className="btn btn-sm btn-ghost" aria-label="Remove block" onClick={() => patchE({ blocks: e.blocks.filter((x) => x.id !== b.id) })}><Trash2 size={12} /></button>}</div>
                    <AnimatePresence initial={false}>{openId === b.id && (
                      <motion.div className="stack tight block-form" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }}>
                        <fieldset disabled={readOnly}><BlockForm block={b} set={setBlock} pickImage={() => setPicker(() => (a: Asset) => setBlock({ ...b, media_id: a.id }))} /></fieldset>
                      </motion.div>)}</AnimatePresence>
                  </Reorder.Item>))}
              </Reorder.Group>
              {e.blocks.length === 0 && <div className="panel empty"><p className="muted">An empty page. Add your first block.</p></div>}
              {!readOnly && <div className="add-blocks">{Object.entries(BLOCK_LABELS).map(([t, l]) => <button key={t} className="btn btn-sm" onClick={() => { const nb = newBlock(t); patchE({ blocks: [...e.blocks, nb] }); setOpenId(nb.id as string); }}><Plus size={13} /> {l}</button>)}</div>}
            </>
          ) : (
            <div className="split-pane">
              <label className="field"><textarea className="tall" placeholder=" " value={e.body} onChange={(ev) => patchE({ body: ev.target.value })} readOnly={readOnly} /><span>Body (blank line = new paragraph, **bold**, - lists)</span></label>
              <div className="panel"><RichText text={e.body} /></div>
            </div>
          )}
        </div>
        <AnimatePresence>
          {panel && (
            <motion.aside className="side-panel panel" initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: 30 }}>
              {panel === "settings" ? (
                <fieldset disabled={readOnly} className="stack tight">
                  <h3 className="h3">Settings</h3>
                  <label className="field"><input placeholder=" " value={e.slug} onChange={(ev) => patchE({ slug: slugify(ev.target.value) })} disabled={live || readOnly} /><span>Slug{live ? " (frozen while live)" : ""}</span></label>
                  <label className="field"><textarea placeholder=" " value={e.summary} onChange={(ev) => patchE({ summary: ev.target.value })} /><span>Summary</span></label>
                  {kind === "articles" && <label className="field"><input placeholder=" " value={e.category} onChange={(ev) => patchE({ category: ev.target.value })} /><span>Category</span></label>}
                  <label className="field"><input placeholder=" " value={(e.tags || []).join(", ")} onChange={(ev) => patchE({ tags: ev.target.value.split(",").map((t) => t.trim()).filter(Boolean) })} /><span>Tags (comma separated)</span></label>
                  <div className="cover-box">{e.cover_url ? <img src={mediaUrl(e.cover_url)} alt="" /> : <span className="muted">No cover</span>}
                    <button className="btn btn-sm" onClick={() => setPicker(() => (a: Asset) => patchE({ cover_id: a.id, cover_url: a.url }))}>Choose cover</button>
                    {e.cover_id && <button className="btn btn-sm btn-ghost" onClick={() => patchE({ cover_id: null, cover_url: null })}>Remove</button>}</div>
                  <label className="field"><input placeholder=" " value={e.seo_title} onChange={(ev) => patchE({ seo_title: ev.target.value })} maxLength={70} /><span>SEO title</span></label>
                  <label className="field"><textarea placeholder=" " value={e.seo_description} onChange={(ev) => patchE({ seo_description: ev.target.value })} maxLength={170} /><span>SEO description</span></label>
                </fieldset>
              ) : (
                <div className="stack tight"><h3 className="h3">Revisions</h3>
                  {revs.data?.results.map((r) => (
                    <div key={r.version} className="rev"><b>v{r.version}</b><span className="muted"> {r.author_name} · {dateLabel(r.created_at)}</span>{r.note && <p className="muted">{r.note}</p>}
                      {!readOnly && r.version !== e.version && <button className="btn btn-sm" onClick={async () => { if (dirty && !confirm("Discard unsaved edits?")) return; try { await manage.restore(kind, id, r.version); toast(`Restored v${r.version} as a new version.`, "ok"); reload(); revs.reload(); } catch (x) { toast((x as Error).message, "err"); } }}>Restore</button>}</div>))}
                </div>)}
            </motion.aside>)}
        </AnimatePresence>
      </div>
      <AnimatePresence>{picker && <Picker onClose={() => setPicker(null)} onPick={picker} />}</AnimatePresence>
    </div>
  );
}

/* ───────── review queue ───────── */
type QItem = { id?: string; slug: string; title: string; status?: string; creator_name?: string; goal_amount?: string; submitted_at?: string };
function ReviewQueue() {
  const toast = useToast();
  const { data, loading, error, reload } = useLoad(async () => { const r = await get<QItem[] | { results: QItem[] }>("/campaigns/review-queue/"); return Array.isArray(r) ? r : r.results || []; }, []);
  const [note, setNote] = useState<Record<string, string>>({});
  const decide = async (slug: string, decision: string) => {
    try { await post(`/campaigns/${slug}/review/`, { decision, note: note[slug] || "" }); toast("Decision recorded.", "ok"); reload(); } catch (x) { toast((x as Error).message, "err"); }
  };
  return (
    <div className="stack"><h1 className="h2">Review queue</h1>
      {loading && <div className="skeleton" style={{ height: 120 }} />}
      {error && <div className="notice err">{error.message} (this queue is for administrators and verification reviewers)</div>}
      {data?.length === 0 && <div className="panel empty"><p className="muted">Nothing is waiting for review.</p></div>}
      {data?.map((c) => (
        <div key={c.slug} className="panel stack tight">
          <div className="row-inline between"><div><b>{c.title}</b><p className="mono muted">{c.creator_name} {c.goal_amount ? `· goal ${c.goal_amount}` : ""}</p></div><Link to={`/campaign/${c.slug}`} className="link-arrow">Open page</Link></div>
          <label className="field"><textarea placeholder=" " value={note[c.slug] || ""} onChange={(ev) => setNote({ ...note, [c.slug]: ev.target.value })} /><span>Note to the creator</span></label>
          <div className="row-inline">
            <button className="btn btn-sm btn-primary" onClick={() => void decide(c.slug, "approved")}>Approve</button>
            <button className="btn btn-sm" onClick={() => void decide(c.slug, "changes_requested")}>Request changes</button>
            <button className="btn btn-sm btn-ghost" onClick={() => void decide(c.slug, "rejected")}>Reject</button></div>
        </div>))}
    </div>
  );
}

/* ───────── ops (read-only) ───────── */
function Table({ rows, cols }: { rows: Record<string, unknown>[]; cols: string[] }) {
  return (
    <div className="table-wrap"><table><thead><tr>{cols.map((c) => <th key={c}>{c.replace(/_/g, " ")}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={String(r.id ?? i)}>{cols.map((c) => <td key={c}>{Array.isArray(r[c]) ? (r[c] as unknown[]).join(", ") : String(r[c] ?? "")}</td>)}</tr>)}</tbody></table></div>
  );
}
function Ops() {
  const [tab, setTab] = useState<"dashboard" | "users" | "audit-logs" | "campaigns">("dashboard");
  const { data, loading, error } = useLoad(() => get<Record<string, unknown>>(`/admin/${tab}/`), [tab]);
  const rows = useMemo(() => (data?.results as Record<string, unknown>[]) || [], [data]);
  return (
    <div className="stack"><h1 className="h2">Operations</h1>
      <p className="muted">Read-only view. Refunds, payouts, ledger and staff-role changes are not in this studio.</p>
      <div className="seg">{(["dashboard", "users", "audit-logs", "campaigns"] as const).map((t) => <button key={t} className={tab === t ? "on" : ""} onClick={() => setTab(t)}>{t.replace("-", " ")}</button>)}</div>
      {loading && <div className="skeleton" style={{ height: 160 }} />}
      {error && <div className="notice err">{error.message}</div>}
      {tab === "dashboard" && data && <div className="stat-tiles">{((data.metrics as { key: string; label: string; value: unknown }[]) || []).map((m) => <div key={m.key} className="panel tile"><span className="mono muted">{m.label}</span><b>{String(m.value)}</b></div>)}</div>}
      {tab === "users" && <Table rows={rows} cols={["email", "display_name", "status", "email_verified", "roles", "created_at"]} />}
      {tab === "audit-logs" && <Table rows={rows} cols={["created_at", "actor", "action", "target_type", "outcome", "reason"]} />}
      {tab === "campaigns" && <Table rows={rows} cols={["title", "status", "creator_name", "goal_amount"]} />}
    </div>
  );
}

/* ───────── root ───────── */
export default function Studio({ section = "overview", id }: { section?: string; id?: string }) {
  const { user, loading } = useSession();
  const me = useLoad(() => (user ? manage.me() : Promise.reject(new Error("anon"))), [user?.id]);
  useEffect(() => { if (!loading && !user) navigate("/login?next=/studio"); }, [loading, user]);
  if (loading || !user || me.loading) return <div className="studio-boot"><div className="skeleton" style={{ height: 200, width: 320 }} /></div>;
  if (!me.data?.can_edit) return (
    <main className="container section center-page"><span className="eyebrow">Staff only</span><h1 className="h1">The Content Studio is for editors.</h1>
      <p className="lead">Your account doesn't have a content-editing role. If that's unexpected, ask an administrator.</p><Link to="/" className="btn btn-primary">Back to the site</Link></main>);
  const can = me.data;
  const s = SECTIONS.some(([k]) => k === section) ? section : "overview";
  return (
    <Shell section={s}>
      {s === "overview" && <Overview can={can} />}
      {(s === "pages" || s === "journal") && (id ? <Editor key={id} section={s} id={id} can={can} /> : <EntryList section={s} />)}
      {s === "media" && <div className="stack"><h1 className="h2">Media library</h1><MediaGrid /></div>}
      {s === "review" && <ReviewQueue />}
      {s === "ops" && <Ops />}
    </Shell>
  );
}
