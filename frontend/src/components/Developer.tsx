import { motion, useInView, useReducedMotion } from "framer-motion";
import {
  Braces,
  Code2,
  Database,
  ExternalLink,
  Layers,
  Server,
  Sparkles,
  Terminal,
  Zap,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { DEVELOPERS } from "../config/developer";
import { Marquee, SplitText } from "../motion/primitives";

type Tok = [string, string]; // [css class, text]

const TECH_STACK: Array<[string, typeof Code2, number, number]> = [
  ["React", Code2, 1, 0],
  ["TypeScript", Braces, 1, 120],
  ["Vite", Zap, 1, 240],
  ["Django", Server, 2, 60],
  ["Python", Terminal, 2, 180],
  ["REST API", Layers, 2, 300],
  ["Database", Database, 3, 90],
  ["Motion", Sparkles, 3, 270],
];

const primaryDeveloper = DEVELOPERS[0];
const developerNames = DEVELOPERS.map((developer) => developer.name);
const teamHeading = developerNames.length > 1
  ? `${developerNames.slice(0, -1).join(", ")} & ${developerNames.at(-1)}`
  : developerNames[0] ?? "The Capital Bridge team";

function codeLines(): Tok[][] {
  const stack = TECH_STACK.slice(0, 5).map(([name]) => `"${name}"`).join(", ");
  return [
    [["k", "const "], ["v", "team"], ["p", " = {"]],
    [["p", "  "], ["n", "developers"], ["p", ": ["], ["s", developerNames.map((name) => `"${name}"`).join(", ")], ["p", "],"]],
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
  const lines = useMemo(() => codeLines(), []);
  const total = lines.reduce(
    (count, line) => count + line.reduce((lineCount, token) => lineCount + token[1].length, 0) + 1,
    0,
  );
  const [visibleCharacters, setVisibleCharacters] = useState(reduce ? total : 0);

  useEffect(() => {
    if (!inView || reduce) {
      if (reduce) setVisibleCharacters(total);
      return;
    }

    const interval = window.setInterval(() => {
      setVisibleCharacters((current) => {
        if (current >= total) {
          window.clearInterval(interval);
          return current;
        }
        return Math.min(current + 2, total);
      });
    }, 28);

    return () => window.clearInterval(interval);
  }, [inView, reduce, total]);

  let remaining = visibleCharacters;

  return (
    <pre
      ref={ref}
      className="dev-code"
      aria-label={`Capital Bridge development team: ${developerNames.join(", ")}`}
    >
      {lines.map((line, lineIndex) => {
        const renderedLine = line.map((token, tokenIndex) => {
          const visibleLength = Math.max(0, Math.min(token[1].length, remaining));
          remaining -= visibleLength;
          return (
            <span key={tokenIndex} className={`t-${token[0]}`}>
              {token[1].slice(0, visibleLength)}
            </span>
          );
        });
        remaining -= 1;
        return <div key={lineIndex}>{renderedLine}</div>;
      })}
      <span className="caret" />
    </pre>
  );
}

function Orbit() {
  return (
    <div className="orbit" aria-hidden="true">
      <i className="o-ring r1" />
      <i className="o-ring r2" />
      <i className="o-ring r3" />
      {[1, 2, 3].map((ring) => (
        <div key={ring} className={`o-spin s${ring}`}>
          {TECH_STACK.filter((item) => item[2] === ring).map(([label, Icon, , angle]) => (
            <div key={label} className="o-slot" style={{ ["--a" as string]: `${angle}deg` }}>
              <span className="o-chip">
                <span className={`o-up u${ring}`}>
                  <Icon size={15} />
                  {label}
                </span>
              </span>
            </div>
          ))}
        </div>
      ))}
      <motion.div
        className="o-core"
        animate={{ scale: [1, 1.05, 1] }}
        transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}
      >
        <img src="/symbol-white.png" alt="" />
      </motion.div>
    </div>
  );
}

export function Developer() {
  const links = DEVELOPERS.flatMap((developer) => developer.links);

  return (
    <section className="dev" aria-labelledby="dev-title">
      <i className="aurora a1" />
      <i className="aurora a2" />
      <i className="aurora a3" />
      <div className="dev-grid-bg" />
      <div className="container dev-in">
        <div className="dev-copy">
          <motion.p
            className="dev-kicker"
            initial={{ opacity: 0, x: -16 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
          >
            <span className="dev-dot" />Built by
          </motion.p>
          <h2 id="dev-title" className="dev-name">
            <SplitText as="span" text={teamHeading} stagger={0.07} />
          </h2>
          <p className="dev-role">
            <span>{DEVELOPERS.length > 1 ? "Development team" : primaryDeveloper?.role ?? "Developer"}</span>
          </p>
          {primaryDeveloper?.blurb && <p className="dev-blurb">{primaryDeveloper.blurb}</p>}
          <Typed />
          {links.length > 0 && (
            <div className="dev-links">
              {links.map((link) => (
                <a
                  key={link.href}
                  href={link.href}
                  target="_blank"
                  rel="noreferrer"
                  className="btn btn-sm btn-outline-light"
                >
                  {link.label}
                  <ExternalLink size={14} />
                </a>
              ))}
            </div>
          )}
        </div>
        <motion.div
          className="dev-visual"
          initial={{ opacity: 0, scale: 0.9 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true, amount: 0.3 }}
          transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
        >
          <Orbit />
        </motion.div>
      </div>
      <Marquee className="dev-marquee" speed={32}>
        {[...TECH_STACK, ...TECH_STACK].map(([label], index) => (
          <span key={`${label}-${index}`} className="dev-tag">
            <i />{label}
          </span>
        ))}
      </Marquee>
    </section>
  );
}
