import { AnimatePresence, motion } from "framer-motion";
import { Bell, BellOff, Clock, Flag, Gift, Lock, MapPin, Send, ShieldCheck } from "lucide-react";
import { FormEvent, useState } from "react";
import { ApiError, del, get, mediaUrl, post } from "../lib/api";
import { Campaign, CampaignUpdate, coverOf, getCampaign, getUpdates, PREVIEW_CAMPAIGNS, progressOf } from "../lib/campaigns";
import { daysLeft, npr, relative, dateLabel } from "../lib/format";
import { Link, navigate } from "../lib/router";
import { useSeo } from "../lib/seo";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";
import { CoverArt } from "../components/CampaignCard";
import { Tags } from "../components/Tags";
import { Faq, RichText } from "../components/Blocks";
import { useToast } from "../components/Toast";

type Comment = { id: string; author_name: string; body: string; created_at: string; parent_id: string | null; status: string };
const TABS = ["campaign", "updates", "plan", "comments"] as const;
type Tab = (typeof TABS)[number];

function Comments({ slug }: { slug: string }) {
  const { user } = useSession();
  const toast = useToast();
  const { data, error, reload } = useLoad(async () => {
    const r = await get<Comment[] | { results: Comment[] }>(`/community/campaigns/${encodeURIComponent(slug)}/comments/`);
    return Array.isArray(r) ? r : r.results || [];
  }, [slug]);
  const [body, setBody] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!body.trim()) return;
    setBusy(true);
    try { await post(`/community/campaigns/${encodeURIComponent(slug)}/comments/`, { body: body.trim() }); setBody(""); toast("Comment posted.", "ok"); reload(); }
    catch (err) { toast((err as Error).message, "err"); } finally { setBusy(false); }
  };
  const top = (data || []).filter((c) => !c.parent_id);
  return (
    <div className="comments">
      {user?.email_verified ? (
        <form onSubmit={submit} className="comment-form">
          <label className="field"><textarea placeholder=" " value={body} maxLength={2000} onChange={(e) => setBody(e.target.value)} /><span>Ask a question or leave encouragement</span></label>
          <button className="btn btn-primary" disabled={busy || !body.trim()}><Send size={14} /> Post</button>
        </form>
      ) : <div className="notice">{user ? "Verify your email to join the conversation." : <><Link to="/login" className="link-arrow">Sign in</Link> to join the conversation.</>}</div>}
      {error && <div className="notice err">{error.message}</div>}
      <AnimatePresence initial={false}>
        {top.map((c) => (
          <motion.article key={c.id} className="comment" layout initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
            <span className="avatar sm">{c.author_name.slice(0, 1).toUpperCase()}</span>
            <div><b>{c.author_name}</b> <span className="muted small">{relative(c.created_at)}</span><p>{c.body}</p></div>
          </motion.article>
        ))}
      </AnimatePresence>
      {data && top.length === 0 && <p className="muted">No comments yet — be the first.</p>}
    </div>
  );
}

function Stats({ c }: { c: Campaign }) {
  const { user } = useSession();
  const toast = useToast();
  const { pct, raised, goal } = progressOf(c);
  const left = daysLeft(c.deadline);
  const { data: opts } = useLoad(() => get<{ checkout_enabled: boolean; message: string }>("/payments/options/").catch(() => null), []);
  const follows = useLoad(async () => {
    if (!user || c.demo) return [] as { campaign_id: string }[];
    const r = await get<{ results?: { campaign_id: string }[] } | { campaign_id: string }[]>("/community/follows/");
    return Array.isArray(r) ? r : r.results || [];
  }, [user?.id, c.id]);
  const following = !!follows.data?.some((f) => String(f.campaign_id) === String(c.id));
  const toggle = async () => {
    if (!user) { navigate("/login"); return; }
    try {
      if (following) await del("/community/follows/", { campaign_id: c.id }); else await post("/community/follows/", { campaign_id: c.id });
      toast(following ? "Unfollowed." : "You'll get updates from this project.", "ok"); follows.reload();
    } catch (e) { toast((e as Error).message, "err"); }
  };
  const message = async () => {
    if (!user) { navigate("/login"); return; }
    try { const r = await post<{ id: string }>("/messages/", { campaign_id: c.id }); navigate(`/dashboard/messages/${r.id}`); }
    catch (e) { toast((e as Error).message, "err"); }
  };
  const open = !!opts?.checkout_enabled;
  return (
    <div className="pstats">
      <div className="bar big"><i style={{ width: `${pct}%` }} /></div>
      <b className="pstat-raised">{raised == null ? "—" : npr(raised)}</b>
      <span className="muted">pledged of {npr(goal)} goal</span>
      <div className="pstat-row"><div><b>{c.confirmed_supporter_count ?? 0}</b><span>backers</span></div><div><b>{pct}%</b><span>funded</span></div>{left != null && <div className={left <= 7 ? "urgent" : ""}><b>{left}</b><span>days to go</span></div>}</div>
      {left != null && left >= 0 && left <= 7 && <p className="p-urgency"><Clock size={12} /> {left === 0 ? "Final day." : `${left} day${left === 1 ? "" : "s"} left.`} Follow to get the latest updates.</p>}
      {open ? <a href="#rewards" className="btn btn-primary btn-lg full">Back this project</a>
        : <button className="btn btn-primary btn-lg full" disabled>Back this project</button>}
      {!open && <p className="pnote"><Lock size={12} /> {opts?.message || "Backing isn't open yet. Payment providers are still being verified."}</p>}
      <ul className="p-assure"><li><ShieldCheck size={13} /> Reviewed before launch</li><li><Bell size={13} /> Updates sent to followers</li><li><Gift size={13} /> Rewards and delivery dates shown up front</li></ul>
      {!c.demo && String(c.creator) !== String(user?.id) && <button className="btn full" onClick={message}>Message innovator</button>}
      <button className="btn full" onClick={toggle} disabled={c.demo}>{following ? <><BellOff size={14} /> Following</> : <><Bell size={14} /> Remind me / follow</>}</button>
    </div>
  );
}

function Rewards({ c, open }: { c: Campaign; open: boolean }) {
  const tiers = c.reward_tiers.filter((t) => t.is_active !== false);
  return (
    <div className="rewards" id="rewards">
      <h3 className="h3">Support this project</h3>
      <div className="reward panel"><b>Pledge without a reward</b><p className="muted">Back the project with an amount of your choice.</p><button className="btn full" disabled={!open}>{open ? "Choose amount" : "Not open yet"}</button></div>
      {tiers.map((t) => (
        <div key={t.id} className="reward panel">
          <b className="reward-amt">{npr(t.amount)} <small>or more</small></b>
          <h4>{t.title}</h4><p className="muted">{t.description}</p>
          <ul className="reward-meta">{t.estimated_delivery && <li>Estimated delivery: {t.estimated_delivery}</li>}{t.quantity_limit ? <li>{t.quantity_limit} available</li> : null}{t.requires_shipping && <li>Ships to your address</li>}</ul>
          <button className="btn btn-primary full" disabled={!open}>{open ? "Select this reward" : "Not open yet"}</button>
        </div>
      ))}
      {tiers.length === 0 && <p className="muted small">This project hasn't added rewards.</p>}
    </div>
  );
}

export default function CampaignPage({ slug }: { slug: string }) {
  const preview = PREVIEW_CAMPAIGNS.find((c) => c.slug === slug);
  const { data, loading, error } = useLoad<Campaign>(async () => (preview ? preview : getCampaign(slug)), [slug]);
  const updates = useLoad<CampaignUpdate[]>(async () => (preview ? [] : getUpdates(slug)), [slug]);
  const opts = useLoad(() => get<{ checkout_enabled: boolean }>("/payments/options/").catch(() => null), []);
  const [tab, setTab] = useState<Tab>("campaign");
  const [shot, setShot] = useState(0);
  const pageMeta = data ? {
    title: `${data.title} | Capital Bridge`,
    description: (data.short_description || data.title).slice(0, 158),
    noindex: Boolean(preview),
    jsonLd: { "@context": "https://schema.org", "@type": "WebPage", name: data.title, description: (data.short_description || "").slice(0, 300), isPartOf: { "@type": "WebSite", name: "Capital Bridge" } },
  } : { title: "Project | Capital Bridge", noindex: true };
  useSeo(`/campaign/${slug}`, pageMeta);

  if (loading) return <main className="page-top container"><div className="skeleton" style={{ height: 480 }} /></main>;
  if (error || !data) {
    const missing = error instanceof ApiError && error.status === 404;
    return <main className="container section center-page"><span className="eyebrow">{missing ? "Not found" : "Error"}</span><h1 className="h1">{missing ? "That project isn't public." : "We couldn't load this project."}</h1><p className="lead">{error?.message}</p><Link to="/discover" className="btn btn-primary">Browse projects</Link></main>;
  }
  const c = data;
  const pics = c.media.filter((m) => m.mime_type.startsWith("image"));
  const cur = pics[shot] || coverOf(c);
  const pub = updates.data || [];
  return (
    <main className="campaign">
      <header className="container p-head">
        <span className="p-cat">{c.category}</span>
        <Tags c={c} max={4} className="p-tags" />
        <h1 className="h1">{c.title}</h1>
        <p className="lead">{c.short_description}</p>
        <p className="muted small p-by">By <b>{c.creator_name}</b> · <MapPin size={13} /> {c.location || "Nepal"}{c.beneficiary_name ? ` · For ${c.beneficiary_name}` : ""}</p>
      </header>
      <section className="container p-top">
        <div className="p-media">
          <div className="p-hero">{cur ? <img src={mediaUrl(cur.file_url)} alt={cur.alt_text || ""} /> : <CoverArt seed={c.category + c.slug} />}</div>
          {pics.length > 1 && <div className="p-thumbs">{pics.map((m, i) => <button key={m.id} className={i === shot ? "on" : ""} onClick={() => setShot(i)} aria-label={`Image ${i + 1}`}><img src={mediaUrl(m.file_url)} alt="" /></button>)}</div>}
        </div>
        <Stats c={c} />
      </section>
      {c.demo && <div className="container" style={{ marginTop: 16 }}><div className="notice"><b>Sample project.</b> Shown because the API can't be reached.</div></div>}
      <div className="p-tabs-wrap"><div className="container"><div className="p-tabs" role="tablist">
        {TABS.map((t) => <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? "on" : ""} onClick={() => setTab(t)}>{t}{t === "updates" && pub.length ? <span className="count">{pub.length}</span> : null}</button>)}
        <span className="p-trust"><ShieldCheck size={13} /> Reviewed before publishing</span>
      </div></div></div>
      <div className="container c-layout">
        <div className="c-main">
          <AnimatePresence mode="wait">
            <motion.div key={tab} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}>
              {tab === "campaign" && (<>
                {c.story ? <RichText text={c.story} /> : <p className="muted">The creator hasn't written the full story yet.</p>}
                {c.faqs.length > 0 && <><h3 className="h2" style={{ marginTop: 48, marginBottom: 12 }}>Frequently asked questions</h3><Faq list={c.faqs.map((f) => ({ q: f.question, a: f.answer }))} /></>}
              </>)}
              {tab === "updates" && (pub.length ? <div className="timeline">{pub.map((u) => (
                <article key={u.id} className="tl-item"><i /><span className="muted small">{dateLabel(u.created_at)}</span><h3 className="h3">{u.title}</h3><RichText text={u.body} /></article>))}</div> : <p className="muted">No public updates yet.</p>)}
              {tab === "plan" && (<div className="plan">
                <h3 className="h2">Where the money goes</h3>
                {c.budget_items.length ? <ul className="budget">{c.budget_items.map((b) => (
                  <li key={b.id}><span>{b.label}<small className="muted">{b.details}</small></span><b>{npr(b.amount)}</b><i style={{ width: `${Math.min(100, (Number(b.amount) / (Number(c.goal_amount) || 1)) * 100)}%` }} /></li>))}</ul> : <p className="muted">No budget breakdown published.</p>}
                <h3 className="h2" style={{ marginTop: 40 }}>Milestones</h3>
                {c.milestones.length ? <ol className="milestones">{c.milestones.map((m, i) => (
                  <li key={m.id}><span>{i + 1}</span><div><b>{m.title}</b><p className="muted">{m.description}</p>{m.due_date && <small className="muted">Due {dateLabel(m.due_date)}</small>}</div></li>))}</ol> : <p className="muted">No milestones published.</p>}
              </div>)}
              {tab === "comments" && (c.demo ? <p className="muted">Comments are available on live projects.</p> : <Comments slug={c.slug} />)}
            </motion.div>
          </AnimatePresence>
          <p className="muted small report"><Flag size={13} /> See something wrong? Report a comment, or contact support from your account.</p>
        </div>
        <aside className="side"><Rewards c={c} open={!!opts.data?.checkout_enabled} /></aside>
      </div>
    </main>
  );
}
