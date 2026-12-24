import { motion } from "framer-motion";
import { ArrowUpRight } from "lucide-react";
import { useState } from "react";
import { mediaUrl } from "../lib/api";
import { publicArticle, publicArticles } from "../lib/cms";
import { dateLabel } from "../lib/format";
import { Link } from "../lib/router";
import { useLoad } from "../lib/useLoad";
import { RichText } from "../components/Blocks";
import { CoverArt } from "../components/CampaignCard";
import { Reveal } from "../motion/primitives";

function List() {
  const [cat, setCat] = useState("");
  const { data, loading, error } = useLoad(() => publicArticles(cat ? { category: cat } : {}), [cat]);
  const all = data?.results || [];
  const cats = Array.from(new Set(all.map((a) => a.category).filter(Boolean)));
  return (
    <main className="page-top container journal">
      <header className="page-head">
        <span className="eyebrow">Journal</span>
        <h1 className="h1">Journal</h1>
        <p className="lead">News, guides and updates from the Capital Bridge team and the projects on the platform.</p>
      </header>
      <div className="chip-row">
        <button className={`chip ${cat === "" ? "on" : ""}`} onClick={() => setCat("")}>All</button>
        {cats.map((c) => <button key={c} className={`chip ${cat === c ? "on" : ""}`} onClick={() => setCat(c)}>{c}</button>)}
      </div>
      {error && <div className="notice err">The journal could not be loaded: {error.message}</div>}
      {loading && <div className="skeleton" style={{ height: 360 }} />}
      {!loading && !error && all.length === 0 && (
        <div className="empty panel"><h3 className="h3">No articles published yet.</h3><p className="muted">Editors publish articles from the Content Studio. Check back soon.</p></div>
      )}
      <div className="journal-grid">
        {all.map((a, i) => (
          <Reveal key={a.id} delay={(i % 3) * 0.08} className={`jcard ${i === 0 ? "feature-card" : ""}`}>
            <Link to={`/journal/${a.slug}`}>
              <div className="jcard-media">{a.cover_url ? <img src={mediaUrl(a.cover_url)} alt={a.cover_alt || ""} loading="lazy" /> : <CoverArt seed={a.slug} />}</div>
              <div className="jcard-body">
                <span className="muted small">{a.category || "Story"} · {a.reading_minutes || 1} min · {dateLabel(a.published_at)}</span>
                <h3 className="h3">{a.title}</h3><p className="muted">{a.summary}</p>
                <span className="link-arrow">Read <ArrowUpRight size={14} /></span>
              </div>
            </Link>
          </Reveal>
        ))}
      </div>
    </main>
  );
}

function Article({ slug }: { slug: string }) {
  const { data, loading, error } = useLoad(() => publicArticle(slug), [slug]);
  if (loading) return <main className="page-top container narrow"><div className="skeleton" style={{ height: 420 }} /></main>;
  if (error || !data) return <main className="container section center-page"><span className="eyebrow">Not found</span><h1 className="h1">That article isn't published.</h1><Link to="/journal" className="btn btn-primary">All articles</Link></main>;
  return (
    <main className="page-top article">
      <header className="container narrow page-head">
        <Link to="/journal" className="link-arrow">← Journal</Link>
        <span className="muted small">{data.category || "Story"} · {data.reading_minutes || 1} min read · {dateLabel(data.published_at)}</span>
        <h1 className="h1">{data.title}</h1>
        {data.summary && <p className="lead">{data.summary}</p>}
        <span className="muted small">By {data.author_name}</span>
      </header>
      {data.cover_url && <motion.img className="article-cover container" src={mediaUrl(data.cover_url)} alt={data.cover_alt || ""} initial={{ opacity: 0, scale: 1.04 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 1.2 }} />}
      <article className="container narrow article-body"><RichText text={data.body} /></article>
    </main>
  );
}

export default function Journal({ slug }: { slug?: string }) {
  return slug ? <Article slug={slug} /> : <List />;
}
