import { AnimatePresence, motion } from "framer-motion";
import { Gift, ShieldCheck, Sparkles, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useConsent } from "../lib/consent";
import { Link, useRoute } from "../lib/router";
import { useSession } from "../lib/session";

const MSGS = [
  { icon: Sparkles, text: "Starting a project is free. Submit it for review when you are ready.", cta: "Start a project", to: "/register" },
  { icon: ShieldCheck, text: "Payments stay off on newly published projects.", cta: "Trust and safety", to: "/trust" },
  { icon: Gift, text: "Follow a project you like and get its updates as it builds.", cta: "Browse projects", to: "/discover" },
];
const KEY = "cb:promo-hidden";

export function PromoBar() {
  const { consent } = useConsent();
  const { path } = useRoute();
  const { user, loading } = useSession();
  const [i, setI] = useState(0);
  const [hidden, setHidden] = useState(() => { try { return sessionStorage.getItem(KEY) === "1"; } catch { return false; } });
  useEffect(() => { if (hidden) return; const t = setInterval(() => setI((v) => (v + 1) % MSGS.length), 5200); return () => clearInterval(t); }, [hidden]);
  if (hidden || path === "/" || loading || user) return null; // no marketing banners for signed-in members; // the home hero already carries this message
  const m = MSGS[i]; const Icon = m.icon;
  return (
    <div className="promo" role="region" aria-label="Announcements">
      <AnimatePresence mode="wait" initial={false}>
        <motion.p key={i} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.3 }}>
          <Icon size={13} /><span>{m.text}</span><Link to={m.to}>{m.cta} →</Link>
        </motion.p>
      </AnimatePresence>
      <button aria-label="Dismiss announcement" onClick={() => { setHidden(true); if (consent.preferences) try { sessionStorage.setItem(KEY, "1"); } catch { /* ignore */ } }}><X size={12} /></button>
    </div>
  );
}
