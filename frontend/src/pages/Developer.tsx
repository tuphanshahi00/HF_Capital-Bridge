import { motion } from "framer-motion";
import { ExternalLink, Mail } from "lucide-react";
import { DEVELOPERS } from "../config/developer";

export default function Developer() {
  return (
    <main className="dev-clean">
      <div className="container">
        <motion.header initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}>
          <p className="dv-kicker"><span />The team</p>
          <h1>Built by two developers.</h1>
          <p className="dev-lead">Capital Bridge was designed and built by Bibek Bista and Tuphan Shahi.</p>
        </motion.header>
        <div className="dev-people">
          {DEVELOPERS.map((d, i) => (
            <motion.article key={d.name} className="dev-person" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 0.15 + i * 0.12, ease: [0.22, 1, 0.36, 1] }}>
              <span className="dev-avatar">{d.initials}</span>
              <div>
                <h2>{d.name}</h2>
                <span className="dev-role">{d.role}</span>
                {d.blurb && <p>{d.blurb}</p>}
                {(d.links.length > 0 || d.email) && (
                  <div className="dev-links">
                    {d.links.map((l) => <a key={l.href} href={l.href} target="_blank" rel="noreferrer">{l.label}<ExternalLink size={13} /></a>)}
                    {d.email && <a href={`mailto:${d.email}`}><Mail size={12} />{d.email}</a>}
                  </div>
                )}
              </div>
            </motion.article>
          ))}
        </div>
      </div>
    </main>
  );
}
