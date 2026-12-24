import { motion } from "framer-motion";
import { ArrowRight, Compass, Home, Search } from "lucide-react";
import { useState } from "react";
import { Link, navigate } from "../lib/router";

function Gap() {
  const draw = (d: number, delay: number) => ({ initial: { pathLength: 0 } as never, animate: { pathLength: 1 } as never, transition: { duration: d, delay, ease: "easeInOut" as const } });
  return (
    <svg className="nf-art" viewBox="0 0 640 250" role="img" aria-label="A bridge with a missing middle section">
      <defs><linearGradient id="nf-c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#163a2c" /><stop offset="1" stopColor="#141715" /></linearGradient></defs>
      <path d="M0 250V170H236L252 190V250Z M640 250V170H404L388 190V250Z" fill="url(#nf-c)" />
      <path d="M0 190H230" stroke="#1e4d3b" strokeWidth="0" />
      <g stroke="#4b8366" strokeWidth="4" strokeLinecap="round" fill="none">
        <motion.path d="M20 170H236 M404 170H620" strokeWidth="6" {...draw(0.9, 0.2)} />
        <motion.path d="M120 170V84 M520 170V84" strokeWidth="6" {...draw(0.7, 0.6)} />
        <motion.path d="M20 170 Q60 100 120 84 Q190 100 236 140" {...draw(1, 0.9)} />
        <motion.path d="M620 170 Q580 100 520 84 Q450 100 404 140" {...draw(1, 0.9)} />
      </g>
      <motion.path d="M236 170H404" stroke="#9cc7b1" strokeWidth="5" strokeLinecap="round" strokeDasharray="2 12" className="nf-dash" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.8 }} />
      <motion.g animate={{ y: [0, -8, 0] }} transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}>
        <circle cx="320" cy="110" r="22" fill="#e7f2ec" stroke="#4b8366" strokeWidth="2" />
        <text x="320" y="118" textAnchor="middle" fontFamily="Montserrat, Inter, sans-serif" fontWeight="800" fontSize="24" fill="#141715">?</text>
      </motion.g>
      <motion.circle cx="214" cy="160" r="6" fill="#1e4d3b" initial={{ opacity: 0 }} animate={{ opacity: 1, x: [0, 12, 0] }} transition={{ delay: 2, duration: 2.4, repeat: Infinity }} />
    </svg>
  );
}

export default function NotFound() {
  const [q, setQ] = useState("");
  return (
    <main className="nf">
      <div className="container nf-in">
        <motion.p className="nf-code" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} aria-hidden>404</motion.p>
        <Gap />
        <motion.div className="nf-copy" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
          <h1 className="h1">This bridge hasn't been built yet</h1>
          <p className="lead">The page you're looking for doesn't exist or has moved. Let's get you back to solid ground.</p>
          <form className="nf-search" onSubmit={(e) => { e.preventDefault(); navigate(`/discover${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`); }}>
            <Search size={16} /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search projects" aria-label="Search projects" /><button className="btn btn-primary">Search</button>
          </form>
          <div className="nf-actions">
            <Link to="/" className="btn btn-lg btn-primary"><Home size={16} /> Go to homepage</Link>
            <Link to="/discover" className="btn btn-lg"><Compass size={16} /> Browse projects</Link>
          </div>
          <div className="nf-links"><span>Popular:</span><Link to="/how-it-works">How it works</Link><Link to="/journal">Journal</Link><Link to="/trust">Trust and safety</Link><Link to="/p/contact">Contact <ArrowRight size={13} /></Link></div>
        </motion.div>
      </div>
    </main>
  );
}
