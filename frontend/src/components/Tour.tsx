import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { ArrowLeft, ArrowRight, Bell, Compass, Lightbulb, ListChecks, LayoutDashboard, PartyPopper, Rocket, UserRound, X, Heart, Receipt } from "lucide-react";
import { ReactNode, useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

export type TourStep = { id: string; target?: string; title: string; body: ReactNode; icon: ReactNode; placement?: "right" | "bottom" | "left" | "top"; cta?: { label: string; to: string } };
type Rect = { top: number; left: number; width: number; height: number };
const PAD = 8;

function measure(target?: string): Rect | null {
  if (!target) return null;
  const el = document.querySelector<HTMLElement>(`[data-tour="${target}"]`);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  const cs = getComputedStyle(el);
  if (r.width < 4 || r.height < 4 || cs.visibility === "hidden" || cs.display === "none") return null;
  return { top: r.top, left: r.left, width: r.width, height: r.height };
}

export function Tour({ steps, open, onClose, onNavigate }: { steps: TourStep[]; open: boolean; onClose: (how: "done" | "skipped") => void; onNavigate?: (to: string) => void }) {
  const reduce = useReducedMotion();
  const [i, setI] = useState(0);
  const [rect, setRect] = useState<Rect | null>(null);
  const [vp, setVp] = useState({ w: window.innerWidth, h: window.innerHeight });
  const [cardH, setCardH] = useState(260);
  const card = useRef<HTMLDivElement>(null);
  const step = steps[i];
  const last = i === steps.length - 1;
  const small = vp.w < 700;

  useEffect(() => { if (open) setI(0); }, [open]);

  // keep the highlighted rectangle in sync with scroll / resize / layout shifts
  useEffect(() => {
    if (!open || !step) return;
    const el = step.target ? document.querySelector<HTMLElement>(`[data-tour="${step.target}"]`) : null;
    if (el) el.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth", inline: "nearest" });
    let raf = 0; let prev = "";
    const tick = () => {
      const r = measure(step.target);
      const key = r ? `${Math.round(r.top)}|${Math.round(r.left)}|${Math.round(r.width)}|${Math.round(r.height)}` : "none";
      if (key !== prev) { prev = key; setRect(r); }
      if (card.current) { const h = card.current.offsetHeight; setCardH((p) => (Math.abs(p - h) > 1 ? h : p)); }
      setVp((p) => (p.w !== window.innerWidth || p.h !== window.innerHeight ? { w: window.innerWidth, h: window.innerHeight } : p));
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [open, i, step, reduce]);

  useLayoutEffect(() => { if (open) card.current?.focus({ preventScroll: true }); }, [open, i]);

  const next = useCallback(() => { if (last) onClose("done"); else setI((v) => v + 1); }, [last, onClose]);
  const back = useCallback(() => setI((v) => Math.max(0, v - 1)), []);
  useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.preventDefault(); onClose("skipped"); }
      else if (e.key === "ArrowRight") { e.preventDefault(); next(); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); back(); }
    };
    window.addEventListener("keydown", k);
    const prev = document.body.style.overflow; document.body.style.overflow = "hidden";
    return () => { window.removeEventListener("keydown", k); document.body.style.overflow = prev; };
  }, [open, next, back, onClose]);

  if (!open || !step) return null;
  const spot = rect ? { top: rect.top - PAD, left: rect.left - PAD, width: rect.width + PAD * 2, height: rect.height + PAD * 2 } : { top: vp.h / 2, left: vp.w / 2, width: 0, height: 0 };

  // card placement: next to the target when there is room, otherwise below/above, always inside the viewport
  const CW = Math.min(380, vp.w - 24);
  let cx = (vp.w - CW) / 2, cy = (vp.h - cardH) / 2;
  if (rect && !small) {
    const pref = step.placement || "bottom";
    const room = { right: vp.w - (rect.left + rect.width) - 24, left: rect.left - 24, bottom: vp.h - (rect.top + rect.height) - 24, top: rect.top - 24 };
    const order = [pref, "right", "bottom", "left", "top"] as const;
    const p = order.find((o) => (o === "right" || o === "left" ? room[o] >= CW + PAD : room[o] >= cardH + PAD)) || "bottom";
    if (p === "right") { cx = rect.left + rect.width + PAD + 14; cy = rect.top + rect.height / 2 - cardH / 2; }
    else if (p === "left") { cx = rect.left - PAD - 14 - CW; cy = rect.top + rect.height / 2 - cardH / 2; }
    else if (p === "bottom") { cx = rect.left + rect.width / 2 - CW / 2; cy = rect.top + rect.height + PAD + 14; }
    else { cx = rect.left + rect.width / 2 - CW / 2; cy = rect.top - PAD - 14 - cardH; }
    cx = Math.min(Math.max(12, cx), vp.w - CW - 12); cy = Math.min(Math.max(12, cy), vp.h - cardH - 12);
  } else if (rect && small) { cx = 12; cy = rect.top + rect.height / 2 > vp.h / 2 ? 12 : vp.h - cardH - 12; }
  const wide = !rect; // centred steps get a roomier card

  return createPortal(
    <div className="tour" role="presentation">
      <div className="tour-block" onClick={(e) => e.stopPropagation()} />
      <motion.div className="tour-spot" initial={false} animate={spot} transition={reduce ? { duration: 0 } : { type: "spring", stiffness: 260, damping: 30 }} aria-hidden>
        {rect && <i className="tour-pulse" />}
      </motion.div>
      <AnimatePresence mode="wait">
        <motion.div key={step.id} ref={card} tabIndex={-1} role="dialog" aria-modal="true" aria-label={`Tour step ${i + 1} of ${steps.length}: ${step.title}`}
          className={`tour-card ${wide ? "wide" : ""}`} style={{ left: cx, top: cy, width: wide ? Math.min(460, vp.w - 24) : CW, ...(wide ? { left: (vp.w - Math.min(460, vp.w - 24)) / 2 } : {}) }}
          initial={reduce ? false : { opacity: 0, y: 10, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -6, transition: { duration: 0.12 } }} transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}>
          <div className="tour-top">
            <span className="tour-step">Step {i + 1} of {steps.length}</span>
            <button className="tour-skip" onClick={() => onClose("skipped")} aria-label="Skip tour"><X size={12} /> Skip tour</button>
          </div>
          <div className="tour-bar" aria-hidden><i style={{ width: `${((i + 1) / steps.length) * 100}%` }} /></div>
          <div className="tour-head"><span className="tour-ic">{step.icon}</span><h2>{step.title}</h2></div>
          <div className="tour-body">{step.body}</div>
          {step.cta && <button className="tour-cta" onClick={() => { onClose("done"); onNavigate?.(step.cta!.to); }}>{step.cta.label} <ArrowRight size={12} /></button>}
          <div className="tour-foot">
            <button className="btn btn-sm" onClick={back} disabled={i === 0}><ArrowLeft size={12} /> Back</button>
            <button className="btn btn-sm btn-primary" onClick={next} autoFocus>{last ? "Finish" : i === 0 ? "Start tour" : "Next"} {!last && <ArrowRight size={12} />}</button>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>,
    document.body,
  );
}

export const MEMBER_STEPS: TourStep[] = [
  { id: "welcome", icon: <PartyPopper size={16} />, title: "Welcome to Capital Bridge", body: (
    <><p>Here's a 1-minute walkthrough of your dashboard. You can skip it at any time and replay it later from your profile menu.</p>
      <ul className="tour-list"><li><Rocket size={13} /> Start and manage your own projects</li><li><Heart size={13} /> Follow projects you believe in</li><li><Receipt size={13} /> Track backing and pre-orders in one place</li></ul></>) },
  { id: "nav", target: "nav", placement: "right", icon: <LayoutDashboard size={16} />, title: "Your menu", body: <p>Everything lives here: your projects, backing, pre-orders, the projects you follow and your notifications. The highlighted item is the page you're on.</p> },
  { id: "kpis", target: "kpis", placement: "bottom", icon: <ListChecks size={16} />, title: "Your numbers at a glance", body: <p>These cards count your projects, contributions, pre-orders and follows. Tap any card to open that section.</p> },
  { id: "start", target: "start", placement: "bottom", icon: <Lightbulb size={16} />, title: "Start a project", body: <p>Describe your idea, add a budget and rewards, then submit it. A reviewer checks every project before it goes public, and you can edit and resubmit if changes are requested.</p> },
  { id: "checklist", target: "checklist", placement: "top", icon: <ListChecks size={16} />, title: "Getting started checklist", body: <p>Three quick steps to set up: verify your email, start a project and follow one you like. Each step checks itself off automatically.</p> },
  { id: "discover", target: "discover", placement: "right", icon: <Compass size={16} />, title: "Find projects to follow", body: <p>Browse projects by category. Follow the ones you like to get updates from their creators here and in your notifications.</p> },
  { id: "bell", target: "bell", placement: "bottom", icon: <Bell size={16} />, title: "Notifications", body: <p>Updates from projects you follow and decisions about your own projects show up here. The number is how many you haven't read yet.</p> },
  { id: "profile", target: "profile", placement: "bottom", icon: <UserRound size={16} />, title: "Your profile menu", body: <p>Open your account settings, change your password, see signed-in devices, replay this tour or sign out.</p> },
  { id: "done", icon: <Rocket size={16} />, title: "You're all set", body: <p>That's everything you need to get going. Ready to share your first idea?</p>, cta: { label: "Start my first project", to: "/dashboard/ideas/new" } },
];
