import { AnimatePresence, LayoutGroup, motion } from "framer-motion";
import { LayoutGrid, List, Search, SlidersHorizontal } from "lucide-react";
import { useDeferredValue, useEffect, useMemo, useState } from "react";
import { CampaignCard, CardSkeletons } from "../components/CampaignCard";
import { CATEGORIES } from "../lib/campaigns";
import { useCampaigns } from "../lib/useCampaigns";

export default function Discover({ query }: { query: URLSearchParams }) {
  const [q, setQ] = useState(query.get("q") || "");
  const [category, setCategory] = useState(query.get("category") || "");
  const [sort, setSort] = useState("newest");
  const [view, setView] = useState<"grid" | "wide">("grid");
  const deferred = useDeferredValue(q);
  useEffect(() => { setCategory(query.get("category") || ""); setQ(query.get("q") || ""); }, [query.toString()]); // eslint-disable-line react-hooks/exhaustive-deps

  const params = useMemo(() => ({ q: deferred.trim(), category, sort }), [deferred, category, sort]);
  const { campaigns, loading, hardError, preview } = useCampaigns(params);
  const shown = preview
    ? campaigns.filter((c) => (!category || c.category === category) && (!deferred || (c.title + c.short_description).toLowerCase().includes(deferred.toLowerCase())))
    : campaigns;

  return (
    <main className="page-top discover">
      <header className="container page-head">
        <h1 className="h1">{category ? `${category[0].toUpperCase()}${category.slice(1)} projects` : "All projects"}</h1>
        <p className="muted">{loading ? "Loading…" : `${shown.length} project${shown.length === 1 ? "" : "s"}`} · every project is reviewed before it is listed.</p>
      </header>

      <div className="container filters">
        <label className="search"><Search size={16} /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search projects, places or creators" aria-label="Search projects" /></label>
        <div className="filter-right">
          <label className="sort"><SlidersHorizontal size={13} />
            <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort projects">
              <option value="newest">Newest</option><option value="ending_soon">Ending soon</option><option value="goal">Largest goal</option>
            </select>
          </label>
          <div className="seg" role="group" aria-label="Layout">
            <button className={view === "grid" ? "on" : ""} onClick={() => setView("grid")} aria-label="Grid view"><LayoutGrid size={14} /></button>
            <button className={view === "wide" ? "on" : ""} onClick={() => setView("wide")} aria-label="List view"><List size={14} /></button>
          </div>
        </div>
      </div>
      <LayoutGroup>
        <div className="container chip-row">
          {["", ...CATEGORIES].map((c) => (
            <button key={c || "all"} className={`chip ${category === c ? "on" : ""}`} onClick={() => setCategory(c)}>
                            <span>{c || "All"}</span>
            </button>
          ))}
        </div>
      </LayoutGroup>

      <section className="container">
        {preview && <div className="notice" style={{ marginBottom: 20 }}><b>Sample data.</b> The API can't be reached; these are examples.</div>}
        {hardError && <div className="notice err">Could not load projects: {hardError.message}</div>}
        <motion.div layout className={`grid-cards ${view}`}>
          {loading && !preview ? <CardSkeletons /> : (
            <AnimatePresence mode="popLayout">
              {shown.map((c) => (
                <motion.div layout key={c.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.25 }}>
                  <CampaignCard c={c} variant={view} />
                </motion.div>
              ))}
            </AnimatePresence>
          )}
        </motion.div>
        {!loading && !hardError && shown.length === 0 && (
          <div className="empty panel"><h3 className="h3">Nothing matches yet.</h3><p className="muted">Try another topic or clear the search. New projects appear as soon as they pass review.</p><button className="btn" onClick={() => { setQ(""); setCategory(""); }}>Clear filters</button></div>
        )}
      </section>
    </main>
  );
}
