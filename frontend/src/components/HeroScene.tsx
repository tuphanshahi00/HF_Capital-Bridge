import { motion } from "framer-motion";

/** Calm backdrop: layered ridges and a suspension bridge that draws itself once. */
export function HeroScene({ ground = "#ffffff" }: { ground?: string }) {
  const hangers = Array.from({ length: 9 }, (_, i) => 640 + i * 20);
  const cy = (x: number) => 440 - 80 * ((x - 720) / 100) ** 2;
  const draw = (duration: number, delay: number) => ({ initial: { pathLength: 0 } as never, animate: { pathLength: 1 } as never, transition: { duration, delay, ease: "easeInOut" as const } });
  return (
    <svg className="hero-scene" viewBox="0 0 1440 560" preserveAspectRatio="xMidYMax slice" aria-hidden>
      <defs>
        <linearGradient id="hs-far" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#2c634d" /><stop offset="1" stopColor="#3f523c" /></linearGradient>
        <linearGradient id="hs-mid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#37795f" /><stop offset="1" stopColor="#275744" /></linearGradient>
        <linearGradient id="hs-near" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#141715" /><stop offset="1" stopColor="#233022" /></linearGradient>
      </defs>
      <path d="M-60 380 L140 300 L260 350 L420 250 L560 340 L700 270 L860 360 L1020 260 L1180 340 L1320 280 L1500 330 V560 H-60Z" fill="url(#hs-far)" opacity=".8" />
      <path d="M-60 450 L180 360 L320 430 L520 330 L700 440 L900 350 L1100 450 L1280 370 L1500 430 V560 H-60Z" fill="url(#hs-mid)" />
      <path d="M-80 500 C150 470 330 480 440 468 L560 470 V560 H-80Z M880 470 L1000 468 C1120 480 1290 470 1520 500 V560 H880Z" fill="url(#hs-near)" />
      <path d="M560 470 H880 V560 H560Z" fill="#273325" />
      <g stroke="#4b8366" strokeWidth="3.5" fill="none" strokeLinecap="round" strokeLinejoin="round">
        <motion.path d="M560 470 H880" strokeWidth="5" {...draw(1, 0.3)} />
        <motion.path d="M620 470 V356 M820 470 V356" strokeWidth="6" {...draw(0.9, 0.8)} />
        <motion.path d="M560 470 Q 596 384 620 358 Q 720 520 820 358 Q 844 384 880 470" {...draw(1.4, 1.1)} />
        {hangers.map((x, i) => <motion.path key={x} d={`M${x} ${cy(x) + 3} V470`} stroke="#9cc7b1" strokeWidth="1.5" initial={{ opacity: 0 }} animate={{ opacity: 0.7 }} transition={{ delay: 2.1 + i * 0.05 }} />)}
      </g>
      <circle r="4" fill="#ffffff" opacity=".9"><animateMotion dur="7s" repeatCount="indefinite" path="M560 462 H880" /></circle>
      <path d="M-20 548 C300 520 600 552 900 534 C1150 520 1300 540 1460 524 V560 H-20Z" fill={ground} />
    </svg>
  );
}
