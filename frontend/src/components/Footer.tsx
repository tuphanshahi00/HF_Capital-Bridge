import { motion } from "framer-motion";
import { ArrowRight, ArrowUp } from "lucide-react";
import { Link } from "../lib/router";
import { useSession } from "../lib/session";
import { Reveal } from "../motion/primitives";
import { useConsent } from "../lib/consent";
import { usePhotoCredit } from "../lib/photoCredit";
import { Logo } from "./Nav";

const COLS: Array<[string, Array<[string, string]>]> = [
  ["Explore", [["All projects", "/discover"], ["Education", "/discover?category=education"], ["Health", "/discover?category=health"], ["Community", "/discover?category=community"], ["Environment", "/discover?category=environment"]]],
  ["Creators", [["How it works", "/how-it-works"], ["Trust and safety", "/trust"], ["My projects", "/dashboard/ideas"], ["Journal", "/journal"]]],
  ["Company", [["About us", "/p/about"], ["Contact", "/p/contact"], ["Developer", "/developer"]]],
  ["Legal", [["Terms of use", "/p/terms"], ["Privacy policy", "/p/privacy"], ["Cookie policy", "/p/cookies"], ["Refund policy", "/p/refunds"], ["Community guidelines", "/p/guidelines"], ["Prohibited projects", "/p/prohibited"]]],
];

export function Footer() {
  const { user } = useSession();
  const { openPanel } = useConsent();
  const credit = usePhotoCredit();
  return (
    <footer className="ft">
      <div className="container">
        <Reveal className="ft-cta">
          <div><h2>Have a project Nepal should see?</h2><p>It's free to draft and submit. You only go live once a reviewer approves it.</p></div>
          <Link to={user ? "/dashboard/ideas/new" : "/register"} className="btn btn-lg btn-light shine">Start a project <ArrowRight size={16} /></Link>
        </Reveal>
      </div>
      <div className="container ft-main">
        <Reveal className="ft-brand">
          <Logo dark />
          <p>Crowdfunding for projects in Nepal. Creators share a plan, backers follow it, and every project is reviewed first.</p>
          <span className="ft-tag">Build · Grow · Prosper</span>
        </Reveal>
        {COLS.map(([title, links], i) => (
          <Reveal key={title} delay={0.05 * (i + 1)} className="ft-col">
            <h4>{title}</h4>
            {links.map(([label, to]) => <Link key={to} to={to}>{label}</Link>)}
            {title === "Creators" && <Link to={user ? "/dashboard" : "/login"}>{user ? "Dashboard" : "Sign in"}</Link>}
          </Reveal>
        ))}
      </div>
      <svg className="ft-ridge" viewBox="0 0 1440 90" preserveAspectRatio="none" aria-hidden>
        <motion.path d="M0 70 L120 52 L220 64 L340 30 L440 58 L560 40 L640 62 H800 L880 44 L1000 20 L1110 54 L1230 36 L1340 58 L1440 46" fill="none" stroke="rgba(156,199,177,.55)" strokeWidth="1.5" strokeLinejoin="round"
          initial={{ pathLength: 0 } as never} whileInView={{ pathLength: 1 } as never} viewport={{ once: true }} transition={{ duration: 2.2, ease: "easeInOut" }} />
        <motion.path d="M640 62 Q720 90 800 62" fill="none" stroke="#4B8366" strokeWidth="2" initial={{ pathLength: 0 } as never} whileInView={{ pathLength: 1 } as never} viewport={{ once: true }} transition={{ duration: 1, delay: 1.6 }} />
      </svg>
      <div className="container ft-bottom">
        <span>© {new Date().getFullYear()} Capital Bridge · Made in Nepal</span>
        <button className="ft-ck" onClick={openPanel}>Cookie settings</button>
        <span className="ft-note">Online payments are not enabled yet.{credit && <> Hero photo: <a href={credit.href} target="_blank" rel="noreferrer noopener">{credit.text.replace("Photo: ", "")}</a>.</>}</span>
        <button className="to-top" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })} aria-label="Back to top"><ArrowUp size={14} /></button>
      </div>
      <div className="ft-word" aria-hidden>CAPITAL BRIDGE</div>
    </footer>
  );
}
