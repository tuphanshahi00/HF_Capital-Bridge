import { motion, useMotionValue, useReducedMotion, useSpring, useTransform } from "framer-motion";
import { useEffect } from "react";

// deterministic stars so the sky is the same on every render
const STARS = (() => { let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; return Array.from({ length: 46 }, () => ({ x: r() * 1440, y: r() * 300, r: 0.7 + r() * 1.3, d: r() * 6 })); })();

const TOWER_L = 430, TOWER_R = 1010, TOP = 306, DECK = 424;
const cableY = (x: number) => { const t = (x - TOWER_L) / (TOWER_R - TOWER_L); return (1 - t) * (1 - t) * TOP + 2 * t * (1 - t) * 470 + t * t * TOP; };
const HANGERS = Array.from({ length: 19 }, (_, i) => TOWER_L + 32 + i * 30);
const MAIN = `M${TOWER_L} ${TOP} Q${(TOWER_L + TOWER_R) / 2} 470 ${TOWER_R} ${TOP}`;
const SIDE_L = `M${TOWER_L} ${TOP} Q230 ${DECK - 50} 30 ${DECK}`;
const SIDE_R = `M${TOWER_R} ${TOP} Q1210 ${DECK - 50} 1410 ${DECK}`;

/** Himalayan dusk behind a suspension bridge: stars, three parallax ridges, cables with light travelling along them. */
export function HeroScene2() {
  const reduce = useReducedMotion();
  const px = useMotionValue(0);
  const sx = useSpring(px, { stiffness: 60, damping: 20 });
  const far = useTransform(sx, (v) => v * -10), mid = useTransform(sx, (v) => v * -22), near = useTransform(sx, (v) => v * -40), sky = useTransform(sx, (v) => v * -4);
  useEffect(() => {
    if (reduce) return;
    const mv = (e: PointerEvent) => px.set(e.clientX / window.innerWidth - 0.5);
    window.addEventListener("pointermove", mv, { passive: true });
    return () => window.removeEventListener("pointermove", mv);
  }, [px, reduce]);
  return (
    <div className="hv" aria-hidden>
      <div className="hv-glow g1" /><div className="hv-glow g2" />
      <motion.svg className="hv-layer hv-stars" viewBox="0 0 1440 300" preserveAspectRatio="xMidYMin slice" style={{ x: sky }}>
        {STARS.map((s, i) => <circle key={i} cx={s.x} cy={s.y} r={s.r} className="hv-star" style={{ animationDelay: `${s.d}s` }} />)}
      </motion.svg>
      <div className="hv-scene">
        <motion.svg className="hv-layer" viewBox="0 0 1440 520" preserveAspectRatio="xMidYMax slice" style={{ x: far }}>
          <defs>
            <linearGradient id="hvFar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3b6fb8" stopOpacity=".55" /><stop offset="1" stopColor="#0f3a78" stopOpacity=".1" /></linearGradient>
          </defs>
          <g transform="translate(0 80)"><path d="M-20 360 L90 300 L170 335 L290 230 L380 310 L470 270 L560 340 L700 240 L790 320 L900 200 L1010 300 L1100 260 L1210 330 L1320 250 L1460 330 V520 H-20Z" fill="url(#hvFar)" />
          <path d="M290 230 L318 258 L296 252 L276 262Z M900 200 L932 236 L908 230 L884 242Z M700 240 L722 262 L704 258 L688 266Z" fill="rgba(220,240,255,.55)" /></g>
        </motion.svg>
        <motion.svg className="hv-layer" viewBox="0 0 1440 520" preserveAspectRatio="xMidYMax slice" style={{ x: mid }}>
          <defs>
            <linearGradient id="hvBr" x1="0" x2="1"><stop offset="0" stopColor="#2563eb" /><stop offset=".5" stopColor="#00bfa6" /><stop offset="1" stopColor="#7fd3c6" /></linearGradient>
            <filter id="hvBlur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3" /></filter>
          </defs>
          <path d="M-20 430 L120 380 L230 415 L350 350 L430 410 L560 380 L680 430 L800 385 L930 425 L1040 360 L1160 415 L1290 370 L1460 425 V520 H-20Z" fill="#0b3166" opacity=".9" />
          {/* bridge */}
          <g className="hv-bridge" fill="none" strokeLinecap="round">
            <path d={`M0 ${DECK} H1440`} stroke="rgba(190,225,255,.55)" strokeWidth="3" />
            <path d={`M0 ${DECK + 9} H1440`} stroke="rgba(190,225,255,.18)" strokeWidth="1.5" />
            <path d={`M${TOWER_L} ${TOP - 6} V${DECK + 40}M${TOWER_R} ${TOP - 6} V${DECK + 40}`} stroke="rgba(200,230,255,.7)" strokeWidth="7" />
            <path d={`M${TOWER_L - 16} ${TOP + 60} H${TOWER_L + 16}M${TOWER_R - 16} ${TOP + 60} H${TOWER_R + 16}`} stroke="rgba(200,230,255,.5)" strokeWidth="4" />
            <path d={MAIN} stroke="rgba(190,225,255,.7)" strokeWidth="2.200" />
            <path d={SIDE_L} stroke="rgba(190,225,255,.55)" strokeWidth="2" /><path d={SIDE_R} stroke="rgba(190,225,255,.55)" strokeWidth="2" />
            {HANGERS.map((x) => <path key={x} d={`M${x} ${cableY(x).toFixed(1)} V${DECK}`} stroke="rgba(190,225,255,.28)" strokeWidth="1" />)}
            <path d={MAIN} stroke="url(#hvBr)" strokeWidth="3.500" className="hv-pulse p1" filter="url(#hvBlur)" />
            <path d={MAIN} stroke="#aef3e7" strokeWidth="2" className="hv-pulse p1" />
            <path d={SIDE_L} stroke="#aef3e7" strokeWidth="2" className="hv-pulse p2" />
            <path d={SIDE_R} stroke="#aef3e7" strokeWidth="2" className="hv-pulse p3" />
          </g>
          <g>{Array.from({ length: 24 }, (_, i) => <circle key={i} cx={40 + i * 60} cy={DECK - 5} r="2" className="hv-lamp" style={{ animationDelay: `${(i % 8) * 0.4}s` }} />)}</g>
        </motion.svg>
        <motion.svg className="hv-layer" viewBox="0 0 1440 520" preserveAspectRatio="xMidYMax slice" style={{ x: near }}>
          <defs><linearGradient id="hvNear" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#0a2a56" /><stop offset="1" stopColor="#041a36" /></linearGradient></defs>
          <path d="M-40 520 V440 L90 420 L200 455 L330 410 L420 452 L520 436 L640 470 H800 L920 440 L1040 462 L1160 418 L1280 452 L1400 424 L1480 440 V520Z" fill="url(#hvNear)" />
          <path d="M-40 440 L90 420 L200 455 L330 410 L420 452 L520 436 L640 470 H800 L920 440 L1040 462 L1160 418 L1280 452 L1400 424 L1480 440" fill="none" stroke="rgba(127,211,198,.5)" strokeWidth="1.500" strokeLinejoin="round" />
          <path d="M-40 505 C260 480 520 510 800 496 C1080 482 1260 508 1500 492 V520 H-40Z" fill="#fff" />
        </motion.svg>
      </div>
    </div>
  );
}
