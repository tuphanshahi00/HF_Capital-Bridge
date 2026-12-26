import { motion, useReducedMotion, useScroll, useSpring, useTransform } from "framer-motion";
import { ArrowRight, Gift, MapPin, Search, ShieldCheck } from "lucide-react";
import { useRef, useState } from "react";
import { useLang, type Lang } from "../lib/lang";
import { ParallaxBg, ParallaxItem } from "../motion/Parallax";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";

const EASE = [0.22, 1, 0.36, 1] as const;
/** Nepali copy is a first draft and should be reviewed by a native speaker before launch. */
const T = {
  en: { pre: "Your project, with ", hl: "Nepal", post: " behind\u00a0you.", lead: "Share a plan, rally backers around it, and keep them following as it grows.", ph: "Search projects, places or creators", search: "Search", start: "Start a project", browse: "Browse projects" },
  ne: { pre: "तपाईंको परियोजना, ", hl: "नेपालको साथमा।", post: "", lead: "योजना साझा गर्नुहोस्, समर्थकहरू जोड्नुहोस्, र परियोजना बढ्दै जाँदा उनीहरूलाई साथमै राख्नुहोस्।", ph: "परियोजना, ठाउँ वा सर्जक खोज्नुहोस्", search: "खोज्नुहोस्", start: "परियोजना सुरु गर्नुहोस्", browse: "परियोजना हेर्नुहोस्" },
} as const;

export function Hero() {
  const { user } = useSession();
  const lang: Lang = useLang();
  const t = T[lang];
  const [q, setQ] = useState("");
  const calm = useReducedMotion();
  const ref = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end start"] });
  const smooth = useSpring(scrollYProgress, { stiffness: 120, damping: 30, mass: 0.4 }); // eases out mouse-wheel steps
  const copyY = useTransform(smooth, [0, 1], [0, calm ? 0 : -70]);
  const copyO = useTransform(smooth, [0, 0.85], [1, calm ? 1 : 0.15]);
  const up = (d: number) => ({ initial: { opacity: 0, y: 14 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.6, delay: d, ease: EASE } });
  const chips = lang === "ne"
    ? [[ShieldCheck, "पहिले समीक्षा", "c1"], [Gift, "रिवार्ड र प्रि-अर्डर", "c2"], [MapPin, "नेपालभरि", "c3"]] as const
    : [[ShieldCheck, "Reviewed first", "c1"], [Gift, "Rewards and pre-orders", "c2"], [MapPin, "Across Nepal", "c3"]] as const;

  return (
    <section ref={ref} className="hh hh-clean hh-bg" lang={lang === "ne" ? "ne" : undefined}>
      <ParallaxBg eager src="/bg/city-glass" speed={9} className="hh-photo" position="78% 60%" scale={1.12} />
      <div className="hh-veil" aria-hidden />
      <div className="container hh-grid">
        <motion.div className="hh-copy" style={{ y: copyY, opacity: copyO }}>
          <motion.h1 className="hh-title" {...up(0.06)}>{t.pre}<span className="hh-hl">{t.hl}</span>{t.post}</motion.h1>
          <motion.p className="hh-lead" {...up(0.14)}>{t.lead}</motion.p>
          <motion.form className="hh-search" role="search" {...up(0.22)} onSubmit={(e) => { e.preventDefault(); navigate(`/discover${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`); }}>
            <Search size={16} aria-hidden />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t.ph} aria-label="Search projects" maxLength={80} />
            <button className="btn btn-primary" type="submit">{t.search}</button>
          </motion.form>
          <motion.div className="hh-actions" {...up(0.3)}>
            <Link to={user ? "/creator/new" : "/register"} className="btn btn-primary btn-lg">{t.start} <ArrowRight size={15} /></Link>
            <Link to="/discover" className="btn btn-lg">{t.browse}</Link>
          </motion.div>
        </motion.div>
        <div className="hh-float" aria-hidden>
          {chips.map(([Icon, label, c], i) => (
            <ParallaxItem key={c} speed={[-0.28, -0.12, -0.36][i]} className={`hh-chipwrap ${c}`}>
              <motion.span className="hh-chip" initial={{ opacity: 0, y: 16 }} animate={calm ? { opacity: 1, y: 0 } : { opacity: 1, y: [0, -6, 0] }} transition={calm ? { duration: 0.5 } : { opacity: { duration: 0.6, delay: 0.5 + i * 0.12 }, y: { duration: 5 + i, repeat: Infinity, ease: "easeInOut", delay: i * 0.6 } }}><Icon size={14} />{label}</motion.span>
            </ParallaxItem>
          ))}
        </div>
      </div>
      <div className="hh-scroll" aria-hidden><span /></div>
    </section>
  );
}
