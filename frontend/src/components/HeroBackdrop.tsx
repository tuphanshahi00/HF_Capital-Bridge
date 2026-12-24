import { motion, useReducedMotion } from "framer-motion";
import { useEffect, useRef } from "react";

type Node = { x: number; y: number; vx: number; vy: number; r: number; hot: boolean; ph: number };

/** Living network: people and projects drifting, linking up when they get close. Reacts to the pointer. */
export function Network() {
  const ref = useRef<HTMLCanvasElement>(null);
  const reduce = useReducedMotion();
  useEffect(() => {
    const cv = ref.current; if (!cv) return;
    const ctx = cv.getContext("2d"); if (!ctx) return;
    const host = cv.parentElement as HTMLElement;
    let w = 0, h = 0, raf = 0, visible = true, t = 0;
    const mouse = { x: -999, y: -999 };
    let nodes: Node[] = [];
    const seed = () => {
      const n = Math.max(28, Math.min(86, Math.round(w / 17)));
      nodes = Array.from({ length: n }, (_, i) => ({ x: Math.random() * w, y: Math.random() * h * 0.82, vx: (Math.random() - 0.5) * 0.28, vy: (Math.random() - 0.5) * 0.22, r: 1.2 + Math.random() * 1.6, hot: i % 9 === 0, ph: Math.random() * 6 }));
    };
    const size = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = host.clientWidth; h = host.clientHeight;
      cv.width = w * dpr; cv.height = h * dpr; cv.style.width = w + "px"; cv.style.height = h + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); seed();
    };
    const link = 128;
    const frame = () => {
      ctx.clearRect(0, 0, w, h); t += 0.016;
      for (const n of nodes) {
        if (!reduce) { n.x += n.vx; n.y += n.vy; }
        if (n.x < -10) n.x = w + 10; if (n.x > w + 10) n.x = -10;
        if (n.y < 0 || n.y > h * 0.84) n.vy *= -1;
      }
      for (let i = 0; i < nodes.length; i++) {
        const a = nodes[i];
        for (let j = i + 1; j < nodes.length; j++) {
          const b = nodes[j]; const d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < link) { ctx.strokeStyle = `rgba(127,211,198,${(1 - d / link) * 0.32})`; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
        }
        const dm = Math.hypot(a.x - mouse.x, a.y - mouse.y);
        if (dm < 170) { ctx.strokeStyle = `rgba(156,195,245,${(1 - dm / 170) * 0.65})`; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(mouse.x, mouse.y); ctx.stroke(); }
      }
      for (const n of nodes) {
        if (n.hot) {
          const pulse = (Math.sin(t * 2 + n.ph) + 1) / 2;
          ctx.fillStyle = `rgba(0,191,166,${0.16 + pulse * 0.2})`; ctx.beginPath(); ctx.arc(n.x, n.y, 6 + pulse * 9, 0, 6.283); ctx.fill();
          ctx.fillStyle = "#4b8366"; ctx.beginPath(); ctx.arc(n.x, n.y, 3.2, 0, 6.283); ctx.fill();
        } else { ctx.fillStyle = "rgba(233,242,237,.75)"; ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, 6.283); ctx.fill(); }
      }
      if (!reduce && visible) raf = requestAnimationFrame(frame);
    };
    size(); frame();
    const ro = new ResizeObserver(() => { size(); if (reduce) frame(); }); ro.observe(host);
    const io = new IntersectionObserver(([e]) => { const was = visible; visible = e.isIntersecting; if (visible && !was && !reduce) raf = requestAnimationFrame(frame); }); io.observe(host);
    const mv = (e: PointerEvent) => { const r = host.getBoundingClientRect(); mouse.x = e.clientX - r.left; mouse.y = e.clientY - r.top; };
    const lv = () => { mouse.x = -999; mouse.y = -999; };
    window.addEventListener("pointermove", mv, { passive: true }); host.addEventListener("pointerleave", lv);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); window.removeEventListener("pointermove", mv); host.removeEventListener("pointerleave", lv); };
  }, [reduce]);
  return <canvas ref={ref} className="hx-net" aria-hidden />;
}

export function HeroBackdrop() {
  return (
    <div className="hx-bg" aria-hidden>
      <i className="mesh m1" /><i className="mesh m2" /><i className="mesh m3" />
      <div className="hx-dots" />
      <Network />
      <svg className="hx-ridge" viewBox="0 0 1440 240" preserveAspectRatio="xMidYMax slice">
        <defs>
          <linearGradient id="rg" x1="0" x2="1"><stop offset="0" stopColor="#1e4d3b" /><stop offset=".5" stopColor="#4b8366" /><stop offset="1" stopColor="#9cc7b1" /></linearGradient>
        </defs>
        <path d="M0 150 L110 110 L200 140 L330 70 L430 130 L540 90 L650 150 L780 80 L900 140 L1010 60 L1130 130 L1250 90 L1350 135 L1440 105 V240 H0Z" fill="rgba(255,255,255,.05)" />
        <path d="M0 190 L140 140 L250 175 L390 115 L500 170 L640 125 L760 180 L900 120 L1040 175 L1170 130 L1300 180 L1440 150 V240 H0Z" fill="rgba(255,255,255,.08)" />
        <motion.path d="M0 190 L140 140 L250 175 L390 115 L500 170 L640 125 L760 180 L900 120 L1040 175 L1170 130 L1300 180 L1440 150" fill="none" stroke="url(#rg)" strokeWidth="2" strokeLinejoin="round" className="ridge-glow"
          initial={{ pathLength: 0 } as never} animate={{ pathLength: 1 } as never} transition={{ duration: 2.4, delay: 0.3, ease: "easeInOut" }} />
        <path d="M0 222 C260 200 520 226 800 212 C1080 198 1260 222 1440 208 V240 H0Z" fill="#ffffff" />
      </svg>
    </div>
  );
}
