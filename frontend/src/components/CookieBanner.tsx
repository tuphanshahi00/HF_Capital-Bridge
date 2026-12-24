import { AnimatePresence, motion } from "framer-motion";
import { Cookie, Lock, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useConsent } from "../lib/consent";
import { Link } from "../lib/router";

function Toggle({ on, onChange, disabled, label }: { on: boolean; onChange?: (v: boolean) => void; disabled?: boolean; label: string }) {
  return <button type="button" role="switch" aria-checked={on} aria-label={label} disabled={disabled} className={`sw ${on ? "on" : ""}`} onClick={() => onChange?.(!on)}><i /></button>;
}

export function CookieBanner() {
  const { decided, consent, panelOpen, openPanel, closePanel, save } = useConsent();
  const [prefs, setPrefs] = useState(consent.preferences);
  const [analytics, setAnalytics] = useState(consent.analytics);
  useEffect(() => { if (panelOpen) { setPrefs(consent.preferences); setAnalytics(consent.analytics); } }, [panelOpen, consent]);
  useEffect(() => {
    if (!panelOpen) return;
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") closePanel(); };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, [panelOpen, closePanel]);

  return (
    <>
      <AnimatePresence>
        {!decided && !panelOpen && (
          <motion.aside className="ck" role="dialog" aria-label="Cookie notice" initial={{ y: 40, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 40, opacity: 0 }} transition={{ type: "spring", stiffness: 260, damping: 28, delay: 0.8 }}>
            <span className="ck-ic"><Cookie size={18} /></span>
            <div className="ck-text">
              <b>We use cookies</b>
              <p>Essential cookies keep you signed in and protect forms. Optional ones remember small choices and, if you allow, help us see which pages are useful. <Link to="/p/cookies">Cookie policy</Link></p>
            </div>
            <div className="ck-btns">
              <button className="btn btn-sm" onClick={openPanel}>Customize</button>
              <button className="btn btn-sm" onClick={() => save({ preferences: false, analytics: false })}>Essential only</button>
              <button className="btn btn-sm btn-primary" onClick={() => save({ preferences: true, analytics: true })}>Accept all</button>
            </div>
          </motion.aside>
        )}
      </AnimatePresence>
      <AnimatePresence>
        {panelOpen && (
          <motion.div className="ck-back" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onMouseDown={(e) => { if (e.target === e.currentTarget) closePanel(); }}>
            <motion.div className="ck-modal" role="dialog" aria-modal="true" aria-label="Cookie settings" initial={{ opacity: 0, y: 24, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: 24 }} transition={{ duration: 0.25 }}>
              <header><h2>Cookie settings</h2><button className="btn btn-icon" onClick={closePanel} aria-label="Close"><X size={16} /></button></header>
              <p className="muted">Choose which optional cookies and storage Capital Bridge may use. You can change this at any time from the footer.</p>
              <ul className="ck-list">
                <li><div><b>Essential <span className="ck-lock"><Lock size={11} /> Always on</span></b><p>Keeps you signed in and protects forms from forged requests. The site does not work without them.</p></div><Toggle on disabled label="Essential cookies" /></li>
                <li><div><b>Preferences</b><p>Remembers small choices, such as a dismissed announcement bar.</p></div><Toggle on={prefs} onChange={setPrefs} label="Preference cookies" /></li>
                <li><div><b>Analytics</b><p>Would help us see which pages are used. Nothing is collected today, and nothing will be unless you turn this on and we add it.</p></div><Toggle on={analytics} onChange={setAnalytics} label="Analytics cookies" /></li>
                <li className="off"><div><b>Advertising</b><p>Not used. We do not track you across other sites.</p></div><Toggle on={false} disabled label="Advertising cookies (not used)" /></li>
              </ul>
              <footer>
                <button className="btn" onClick={() => save({ preferences: false, analytics: false })}>Essential only</button>
                <button className="btn" onClick={() => save({ preferences: true, analytics: true })}>Accept all</button>
                <button className="btn btn-primary" onClick={() => save({ preferences: prefs, analytics })}>Save choices</button>
              </footer>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
