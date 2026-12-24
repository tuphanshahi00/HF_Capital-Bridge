import { motion, useInView, useReducedMotion } from "framer-motion";
import { Braces, Code2, Database, ExternalLink, Layers, Server, Sparkles, Terminal, Zap } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { DEVELOPER as D } from "../config/developer";
import { Marquee, SplitText } from "../motion/primitives";

type Tok = [string, string]; // [css class, text]
function codeLines(): Tok[][] {
  const stack = D.stack.slice(0, 5).map((s) => `"${s}"`).join(", ");
  return [
    [["k", "const "], ["v", "developer"], ["p", " = {"]],
    [["p", "  "], ["n", "name"], ["p", ": "], ["s", `"${D.name}"`], ["p", ","]],
    [["p", "  "], ["n", "role"], ["p", ": "], ["s", `"${D.role}"`], ["p", ","]],
    [["p", "  "], ["n", "stack"], ["p", ": ["], ["s", stack], ["p", "],"]],
    [["p", "  "], ["n", "building"], ["p", ": "], ["s", '"Capital Bridge"'], ["p", ","]],
    [["p", "  "], ["n", "mission"], ["p", ": "], ["s", '"Build. Grow. Prosper."'], ["p", ","]],
    [["p", "};"]],
  ];
}

function Typed() {
  const ref = useRef<HTMLPreElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.4 });
  const reduce = useReducedMotion();
  const lines = codeLines();
  const total = lines.reduce((n, l) => n + l.reduce((m, t) => m + t[1].length, 0) + 1, 0);
  const [n, setN] = useState(reduce ? total : 0);
  useEffect(() => {
    if (!inView || reduce) { if (reduce) setN(total); return; }
    const t = setInterval(() => setN((v) => { if (v >= total) { clearInterval(t); return v; } return v + 2; }), 28);
    return () => clearInterval(t);
  }, [inView, reduce, total]);
  let left = n;
  return (
    <pre ref={ref} className="dev-code" aria-label={`const developer = { name: ${D.name}, role: ${D.role} }`}>
      {lines.map((l, i) => {
        const row = l.map((t, j) => { const take = Math.max(0, Math.min(t[1].length, left)); left -= take; return <span key={j} className={`t-${t[0]}`}>{t[1].slice(0, take)}</span>; });
        left -= 1;
        return <div key={i}>{row}</div>;
      })}
      <span className="caret" />
    </pre>
  );
}

const ORBIT: Array<[string, typeof Code2, number, number]> = [
  ["React", Code2, 1, 0], ["TypeScript", Braces, 1, 120], ["Vite", Zap, 1, 240],
  ["Django", Server, 2, 60], ["Python", Terminal, 2, 180], ["REST API", Layers, 2, 300],
  ["Database", Database, 3, 90], ["Motion", Sparkles, 3, 270],
];

function Orbit() {
  return (
    <div className="orbit" aria-hidden>
      <i className="o-ring r1" /><i className="o-ring r2" /><i className="o-ring r3" />
      {[1, 2, 3].map((r) => (
        <div key={r} className={`o-spin s${r}`}>
          {ORBIT.filter((o) => o[2] === r).map(([label, Icon, , a]) => (
            <div key={label} className="o-slot" style={{ ["--a" as string]: `${a}deg` }}>
              <span className="o-chip"><span className={`o-up u${r}`}><Icon size={15} />{label}</span></span>
            </div>
          ))}
        </div>
      ))}
      <motion.div className="o-core" animate={{ scale: [1, 1.05, 1] }} transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}>
        <img src="/symbol-white.png" alt="" />
      </motion.div>
    </div>
  );
}

export function Developer() {
  return (
    <section className="dev" aria-labelledby="dev-title">
      <i className="aurora a1" /><i className="aurora a2" /><i className="aurora a3" /><div className="dev-grid-bg" />
      <div className="container dev-in">
        <div className="dev-copy">
          <motion.p className="dev-kicker" initial={{ opacity: 0, x: -16 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }}><span className="dev-dot" />Built by</motion.p>
          <h2 id="dev-title" className="dev-name"><SplitText as="span" text={D.name} stagger={0.07} /></h2>
          <p className="dev-role"><span>{D.role}</span> · {D.location}</p>
          <p className="dev-blurb">{D.blurb}</p>
          <Typed />
          {D.links.length > 0 && <div className="dev-links">{D.links.map((l) => <a key={l.href} href={l.href} target="_blank" rel="noreferrer" className="btn btn-sm btn-outline-light">{l.label}<ExternalLink size={14} /></a>)}</div>}
        </div>
        <motion.div className="dev-visual" initial={{ opacity: 0, scale: 0.9 }} whileInView={{ opacity: 1, scale: 1 }} viewport={{ once: true, amount: 0.3 }} transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}>
          <Orbit />
        </motion.div>
      </div>
      <Marquee className="dev-marquee" speed={32}>{[...D.stack, ...D.stack].map((s, i) => <span key={i} className="dev-tag"><i />{s}</span>)}</Marquee>
    </section>
  );
}
