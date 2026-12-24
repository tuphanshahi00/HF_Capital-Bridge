import { AnimatePresence, motion, useScroll, useTransform } from "framer-motion";
import { ArrowRight, Bell, ClipboardCheck, Plus, Target, Layers, BookOpen, Briefcase, Cpu, Gift, GraduationCap, HeartPulse, Leaf, Palette, ShieldCheck, Siren, Users } from "lucide-react";
import { useRef, useState } from "react";
import { Blocks } from "../components/Blocks";
import { CampaignCard, CardSkeletons, CoverArt } from "../components/CampaignCard";
import { Hero } from "../components/Hero";
import { Campaign, coverOf, progressOf } from "../lib/campaigns";
import { mediaUrl } from "../lib/api";
import { publicArticles, publicPage } from "../lib/cms";
import { dateLabel, daysLeft, npr } from "../lib/format";
import { Link } from "../lib/router";
import { useSession } from "../lib/session";
import { useCampaigns } from "../lib/useCampaigns";
import { useLoad } from "../lib/useLoad";
import { ErrorState } from "../components/ErrorViews";
import { Counter, Reveal, Stagger, StaggerItem } from "../motion/primitives";
import { ParallaxBg, ScrollText } from "../motion/Parallax";

const CATS: Array<[string, typeof Leaf]> = [
  ["education", GraduationCap], ["health", HeartPulse], ["community", Users], ["environment", Leaf],
  ["livelihood", Briefcase], ["arts", Palette], ["technology", Cpu], ["emergency", Siren],
];

function Featured() {
  const { campaigns, loading, preview } = useCampaigns({ sort: "newest" });
  const [main, ...rest] = campaigns;
  if (!loading && !main) return null;
  return (
    <section className="section tight">
      <div className="container">
        {preview && <div className="notice" style={{ marginBottom: 16 }}><b>Sample data.</b> The API can't be reached, so these projects are examples.</div>}
        {loading ? <div className="skeleton" style={{ height: 420 }} /> : main && (
          <div className="hero-grid">
            <div><p className="label">Featured project</p><CampaignCard c={main} variant="feature" /></div>
            <div><p className="label">Recent projects</p><Stagger className="compact-list">{rest.slice(0, 4).map((c) => <StaggerItem key={c.id}><CampaignCard c={c} variant="compact" /></StaggerItem>)}</Stagger>
              {rest.length === 0 && <p className="muted">More projects will appear here as they are approved.</p>}</div>
          </div>
        )}
      </div>
    </section>
  );
}

function Explore() {
  const [sort, setSort] = useState<"newest" | "ending_soon" | "goal">("newest");
  const { campaigns, loading, hardError, reload } = useCampaigns({ sort });
  return (
    <section className="section">
      <div className="container">
        <div className="section-head"><h2 className="h1">Explore projects</h2>
          <div className="seg">{([["newest", "New"], ["ending_soon", "Ending soon"], ["goal", "Biggest goals"]] as const).map(([k, l]) => <button key={k} className={sort === k ? "on" : ""} onClick={() => setSort(k)}>{l}</button>)}</div></div>
        {hardError ? <ErrorState error={hardError} onRetry={reload} /> : loading ? <div className="grid-cards"><CardSkeletons n={4} /></div> : <Stagger key={sort} className="grid-cards" gap={0.06}>{campaigns.slice(0, 8).map((c) => <StaggerItem key={c.id}><CampaignCard c={c} /></StaggerItem>)}</Stagger>}
        {!loading && !hardError && campaigns.length === 0 && <p className="muted">Nothing here yet.</p>}
        <div style={{ marginTop: 28 }}><Link to="/discover" className="link-arrow">See all projects <ArrowRight size={14} /></Link></div>
      </div>
    </section>
  );
}

function Categories() {
  return (
    <section className="section alt">
      <div className="container">
        <h2 className="h1" style={{ marginBottom: 24 }}>Browse by category</h2>
        <Stagger className="cat-grid" gap={0.05}>{CATS.map(([c, Icon]) => <StaggerItem key={c}><Link to={`/discover?category=${c}`} className="cat-tile"><span className="cat-ic"><Icon size={21} /></span><b>{c}</b><ArrowRight size={14} className="cat-go" /></Link></StaggerItem>)}</Stagger>
      </div>
    </section>
  );
}

function Stats({ count, goal, places }: { count: number; goal: number; places: number }) {
  return (
    <section className="stats-band has-bg">
      <ParallaxBg src="/bg/mountains" speed={14} className="bg-mount" />
      <div className="container stats-row">
        <div><b><Counter value={count} /></b><span>projects live</span></div>
        <div><b><Counter value={places} /></b><span>places across Nepal</span></div>
        <div><b>{goal ? npr(goal, true) : "–"}</b><span>total funding sought</span></div>
      </div>
    </section>
  );
}

const STEPS = [
  ["1", "Share your plan", "Describe the project, set a goal, add a budget, milestones and rewards."],
  ["2", "Get reviewed", "A reviewer checks the details and can ask for changes before it goes live."],
  ["3", "Rally backers", "People follow, back and pre-order. You post updates as you build."],
];
const WHY: Array<[typeof Leaf, string, string]> = [
  [ClipboardCheck, "Reviewed first", "A reviewer reads every project before it is listed, and can ask for changes."],
  [Target, "Clear plans", "Goals, budgets, milestones and rewards are shown up front so backers know what they are following."],
  [Layers, "Rewards and pre-orders", "Creators can offer rewards with limits and delivery dates, so supporters know what to expect."],
  [Bell, "Stay in the loop", "Follow a project and get updates from the creator as the work moves along."],
];
function Why() {
  return (
    <section className="section alt has-bg">
      <ParallaxBg src="/bg/haze" speed={10} className="bg-haze" position="center bottom" />
      <div className="container">
        <div className="section-head"><h2 className="h1">Why Capital Bridge</h2></div>
        <Stagger className="why-grid" gap={0.1}>{WHY.map(([Icon, t, d]) => <StaggerItem key={t} className="why-card spot"><span className="why-ic"><Icon size={19} /></span><h3 className="h3">{t}</h3><p className="muted">{d}</p></StaggerItem>)}</Stagger>
      </div>
    </section>
  );
}

const FAQS: Array<[string, string]> = [
  ["Is it free to start a project?", "Yes. You can draft and submit a project for free. It goes live only after a reviewer approves it."],
  ["Can I pledge or pay today?", "Not yet. Online payments are not enabled, so you can follow projects and see their plans, but no money moves on the platform right now."],
  ["What happens after I submit?", "A reviewer checks your project. They may approve it, or ask you to change something first. You can edit and resubmit."],
  ["What can't be listed?", "Some kinds of projects are not allowed. The full list is on the prohibited projects page."],
  ["What will it cost creators?", "Fees have not been published yet. They will be shown clearly before payments are turned on."],
];
function Faq() {
  const [open, setOpen] = useState<number | null>(0);
  return (
    <section className="section">
      <div className="container faq-wrap">
        <div><p className="label">FAQ</p><h2 className="h1">Questions, answered</h2><p className="muted" style={{ marginTop: 10 }}>Still unsure? <Link to="/p/contact" className="link-arrow">Contact us</Link></p></div>
        <div className="faq2">
          {FAQS.map(([q, a], i) => (
            <div key={q} className={`faq2-item ${open === i ? "open" : ""}`}>
              <button aria-expanded={open === i} onClick={() => setOpen(open === i ? null : i)}><span>{q}</span><Plus size={16} /></button>
              <AnimatePresence initial={false}>{open === i && <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }} style={{ overflow: "hidden" }}><p>{a}{i === 3 && <> <Link to="/p/prohibited" className="link-arrow">Read the list</Link></>}</p></motion.div>}</AnimatePresence>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function Steps() {
  return (
    <section className="section has-bg steps-sec">
      <ParallaxBg src="/bg/city-white" speed={8} className="bg-city" position="center bottom" />
      <div className="container">
        <div className="section-head"><h2 className="h1">How Capital Bridge works</h2><Link to="/how-it-works" className="link-arrow">Learn more <ArrowRight size={14} /></Link></div>
        <Stagger className="steps-grid" gap={0.14}>{STEPS.map(([n, t, d]) => <StaggerItem key={n} className="step-card"><span className="step-num">{n}</span><h3 className="h3">{t}</h3><p className="muted">{d}</p></StaggerItem>)}</Stagger>
      </div>
    </section>
  );
}

function Walk() {
  const { user } = useSession();
  return (
    <section className="walk">
      <div className="container">
        <div className="walk-card">
          <ParallaxBg src="/bg/walker" speed={12} className="walk-img" position="center 55%" scale={1.05} />
          <div className="walk-veil" aria-hidden />
          <Reveal className="walk-copy">
            <p className="label">Start small</p>
            <h2>Every big project begins with one step.</h2>
            <p>Draft your plan in the dashboard, add rewards and a budget, and send it to a reviewer when you are ready.</p>
            <div className="walk-actions">
              <Link to={user ? "/dashboard/ideas/new" : "/register"} className="btn btn-lg btn-light">Start a project <ArrowRight size={15} /></Link>
              <Link to="/how-it-works" className="btn btn-lg btn-ghost-light">How it works</Link>
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

function Latest() {
  const { data } = useLoad(() => publicArticles(), []);
  const list = (data?.results || []).slice(0, 3);
  if (!list.length) return null;
  return (
    <section className="section">
      <div className="container section-head"><h2 className="h1">From the journal</h2><Link to="/journal" className="link-arrow">All articles <ArrowRight size={14} /></Link></div>
      <div className="container journal-grid">{list.map((a) => (
        <article key={a.id} className="jcard"><Link to={`/journal/${a.slug}`}>
          <div className="jcard-media">{a.cover_url ? <img src={mediaUrl(a.cover_url)} alt={a.cover_alt || ""} loading="lazy" /> : <div className="jcard-ph"><BookOpen size={24} /></div>}</div>
          <div className="jcard-body"><span className="muted small">{a.category || "Article"} · {dateLabel(a.published_at)}</span><h3 className="h3">{a.title}</h3><p className="muted">{a.summary}</p></div>
        </Link></article>))}</div>
    </section>
  );
}

export default function Home() {
  const { campaigns } = useCampaigns({});
  const { data: cms } = useLoad(() => publicPage("home"), []);
  const goal = campaigns.reduce((s, c) => s + (Number(c.goal_amount) || 0), 0);
  const places = new Set(campaigns.map((c) => c.location).filter(Boolean)).size;
  return (
    <main>
      <Hero />
      <Featured />
      <Why />
      <Explore />
      <Categories />
      <ScrollText text="BUILD · GROW · PROSPER" />
      <Walk />
      <Stats count={campaigns.length} goal={goal} places={places} />
      {cms?.blocks?.length ? <div className="cms-home"><Blocks blocks={cms.blocks} /></div> : <Steps />}
      <Latest />
      <Faq />
    </main>
  );
}
