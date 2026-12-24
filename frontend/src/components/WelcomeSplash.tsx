import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";

const EASE = [0.22, 1, 0.36, 1] as const;

/** Welcome screen shown once after signing in or creating an account. Click, Esc or Enter skips it. */
export function WelcomeSplash({ name, first, onDone }: { name: string; first: boolean; onDone: () => void }) {
  const reduce = useReducedMotion();
  const [open, setOpen] = useState(true);
  const total = reduce ? 700 : 3200;
  useEffect(() => {
    const t = window.setTimeout(() => setOpen(false), total);
    const k = (e: KeyboardEvent) => { if (e.key === "Escape" || e.key === "Enter") setOpen(false); };
    window.addEventListener("keydown", k);
    return () => { clearTimeout(t); window.removeEventListener("keydown", k); };
  }, [total]);
  const words = name.split(/\s+/).filter(Boolean);

  return (
    <AnimatePresence onExitComplete={onDone}>
      {open && (
        <motion.div className="wsp" role="status" aria-live="polite" onClick={() => setOpen(false)}
          initial={{ opacity: 1 }} animate={{ opacity: 1 }}
          exit={{ opacity: 0, scale: reduce ? 1 : 1.04, filter: reduce ? "none" : "blur(10px)", transition: { duration: reduce ? 0.2 : 0.7, ease: [0.4, 0, 0.2, 1] } }}>
          <div className="wsp-bg" aria-hidden><i className="a" /><i className="b" /></div>
          <div className="wsp-grid" aria-hidden />

          <svg className="wsp-bridge" viewBox="0 0 1200 300" preserveAspectRatio="xMidYMax slice" aria-hidden>
            <defs>
              <linearGradient id="wspg" x1="0" x2="1"><stop offset="0" stopColor="#1e4d3b" stopOpacity="0" /><stop offset=".5" stopColor="#9cc7b1" /><stop offset="1" stopColor="#1e4d3b" stopOpacity="0" /></linearGradient>
            </defs>
            <motion.path d="M0 262 C 300 70, 900 70, 1200 262" fill="none" stroke="url(#wspg)" strokeWidth="2" strokeLinecap="round" pathLength={1} strokeDasharray={1}
              initial={reduce ? false : { strokeDashoffset: 1 }} animate={{ strokeDashoffset: 0 }} transition={{ duration: 1.6, delay: 0.2, ease: EASE }} />
            <motion.path d="M0 286 C 320 120, 880 120, 1200 286" fill="none" stroke="rgba(255,255,255,.14)" strokeWidth="1.2" pathLength={1} strokeDasharray={1}
              initial={reduce ? false : { strokeDashoffset: 1 }} animate={{ strokeDashoffset: 0 }} transition={{ duration: 1.8, delay: 0.4, ease: EASE }} />
            {!reduce && [150, 330, 510, 690, 870, 1050].map((x, i) => {
              const y = 262 - Math.sin((x / 1200) * Math.PI) * 142 + 0; // follows the arc closely
              return <motion.line key={x} x1={x} x2={x} y1={y + 6} y2={300} stroke="rgba(156,199,177,.35)" strokeWidth="1"
                initial={{ opacity: 0, scaleY: 0 }} animate={{ opacity: 1, scaleY: 1 }} style={{ transformOrigin: `${x}px 300px` }} transition={{ delay: 0.9 + i * 0.08, duration: 0.6, ease: EASE }} />;
            })}
          </svg>

          <div className="wsp-core">
            <motion.div className="wsp-mark" initial={reduce ? false : { opacity: 0, scale: 0.8, filter: "blur(14px)" }} animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }} transition={{ duration: 1, delay: 0.15, ease: EASE }}>
              <span className="wsp-halo" aria-hidden />
              <img src="/symbol-white.svg" alt="" width={190} height={86} />
              <span className="wsp-shine" aria-hidden />
            </motion.div>

            <motion.p className="wsp-kick" initial={reduce ? false : { opacity: 0, letterSpacing: "0.5em" }} animate={{ opacity: 1, letterSpacing: "0.22em" }} transition={{ duration: 0.9, delay: 0.7, ease: EASE }}>
              {first ? "Welcome to Capital Bridge" : "Welcome back"}
            </motion.p>

            <h1 className="wsp-name" aria-label={name}>
              {words.map((w, i) => (
                <span className="wsp-w" key={i} aria-hidden>
                  <motion.span initial={reduce ? false : { y: "105%" }} animate={{ y: 0 }} transition={{ duration: 0.8, delay: 0.95 + i * 0.12, ease: EASE }}>{w}</motion.span>
                </span>
              ))}
            </h1>

            <motion.p className="wsp-sub" initial={reduce ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 1.5 }}>
              {first ? "Your workspace is ready." : "Taking you to your dashboard."}
            </motion.p>

            <div className="wsp-line" aria-hidden><motion.i initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ duration: (total - 400) / 1000, ease: "easeInOut" }} /></div>
          </div>
          <small className="wsp-skip">Click anywhere to skip</small>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
