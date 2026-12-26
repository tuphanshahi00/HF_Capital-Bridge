import { animate, motion, useInView, useMotionValue, useReducedMotion, useScroll, useSpring } from "framer-motion";
import { createContext, CSSProperties, ElementType, HTMLAttributes, ReactNode, useContext, useEffect, useRef, useState } from "react";

/* Restrained motion: short fades, no scroll hijacking. Everything is skipped under prefers-reduced-motion. */
type Scroller = { scrollTo: (y: number, immediate?: boolean) => void };
const ScrollerCtx = createContext<Scroller>({ scrollTo: (y) => window.scrollTo(0, y) });
export const useScroller = () => useContext(ScrollerCtx);
export function SmoothScroll({ children }: { children: ReactNode }) {
  return <ScrollerCtx.Provider value={{ scrollTo: (y) => window.scrollTo(0, y) }}>{children}</ScrollerCtx.Provider>;
}

export function Reveal({
  children, delay = 0, y = 14, as = "div", className, style, once = true, amount = 0.15, ...rest
}: {
  children: ReactNode; delay?: number; y?: number; as?: "div" | "section" | "li" | "article" | "p" | "span"; className?: string;
  style?: CSSProperties; once?: boolean; amount?: number;
} & Omit<HTMLAttributes<HTMLElement>, "children" | "style" | "className">) {
  const reduce = useReducedMotion();
  const Tag = motion[as] as ElementType;
  return (
    <Tag className={className} style={style} initial={reduce ? false : { opacity: 0, y }} whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once, amount: 0.01, margin: "0px 0px 240px 0px" }} transition={{ duration: 0.45, delay, ease: [0.22, 1, 0.36, 1] }} {...rest}>
      {children}
    </Tag>
  );
}

/** Word-by-word heading reveal. */
export function SplitText({ text, as: Tag = "h1", className, delay = 0, stagger = 0.06, gradientWords = [] }: { text: string; as?: "h1" | "h2" | "h3" | "p" | "span"; className?: string; delay?: number; stagger?: number; gradientWords?: string[] }) {
  const Comp = motion[Tag] as ElementType;
  const reduce = useReducedMotion();
  const words = text.split(" ");
  return (
    <Comp className={className} aria-label={text} initial={reduce ? false : "hidden"} whileInView="show" viewport={{ once: true, amount: 0.01, margin: "0px 0px 240px 0px" }} transition={{ staggerChildren: stagger, delayChildren: delay }}>
      {words.map((w, i) => (
        <span key={i} aria-hidden style={{ display: "inline-block", overflow: "hidden", verticalAlign: "bottom", paddingBottom: ".12em", marginBottom: "-.12em" }}>
          <motion.span className={gradientWords.includes(w) ? "grad-text" : undefined} style={{ display: "inline-block" }} variants={{ hidden: { y: "110%", opacity: 0 }, show: { y: 0, opacity: 1, transition: { duration: 0.7, ease: [0.22, 1, 0.36, 1] } } }}>{w}</motion.span>
          {i < words.length - 1 ? "\u00A0" : ""}
        </span>
      ))}
    </Comp>
  );
}

/** Staggered children: wrap items in <Stagger> and give each child <StaggerItem>. */
export function Stagger({ children, className, gap = 0.08, delay = 0, style }: { children: ReactNode; className?: string; gap?: number; delay?: number; style?: CSSProperties }) {
  const reduce = useReducedMotion();
  return <motion.div className={className} style={style as never} initial={reduce ? false : "hidden"} whileInView="show" viewport={{ once: true, amount: 0.01, margin: "0px 0px 240px 0px" }} transition={{ staggerChildren: gap, delayChildren: delay }}>{children}</motion.div>;
}
export function StaggerItem({ children, className, y = 14 }: { children: ReactNode; className?: string; y?: number }) {
  return <motion.div className={className} variants={{ hidden: { opacity: 0, y }, show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.22, 1, 0.36, 1] } } }}>{children}</motion.div>;
}

export function Counter({ value, prefix = "", suffix = "", duration = 0.6, decimals = 0, className }: { value: number; prefix?: string; suffix?: string; duration?: number; decimals?: number; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.6 });
  const reduce = useReducedMotion();
  const [shown, setShown] = useState(reduce ? value : 0);
  useEffect(() => {
    if (!inView) return;
    if (reduce) { setShown(value); return; }
    const c = animate(0, value, { duration, ease: [0.16, 1, 0.3, 1], onUpdate: (v) => setShown(v) });
    return () => c.stop();
  }, [inView, value, duration, reduce]);
  const text = new Intl.NumberFormat("en", { minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(shown);
  return <span ref={ref} className={className}>{prefix}{text}{suffix}</span>;
}

export function Magnetic({ children, strength = 0.25, className }: { children: ReactNode; strength?: number; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  const x = useMotionValue(0), y = useMotionValue(0);
  const sx = useSpring(x, { stiffness: 220, damping: 16 }), sy = useSpring(y, { stiffness: 220, damping: 16 });
  return (
    <motion.div ref={ref} className={className} style={{ x: sx, y: sy, display: "inline-block" }}
      onPointerMove={(e) => { if (reduce || !ref.current) return; const r = ref.current.getBoundingClientRect(); x.set((e.clientX - r.left - r.width / 2) * strength); y.set((e.clientY - r.top - r.height / 2) * strength); }}
      onPointerLeave={() => { x.set(0); y.set(0); }}>{children}</motion.div>
  );
}

export function Tilt({ children, className, max = 6 }: { children: ReactNode; className?: string; max?: number }) {
  const reduce = useReducedMotion();
  const rx = useMotionValue(0), ry = useMotionValue(0);
  const srx = useSpring(rx, { stiffness: 160, damping: 18 }), sry = useSpring(ry, { stiffness: 160, damping: 18 });
  return (
    <motion.div className={className} style={{ rotateX: srx, rotateY: sry, transformPerspective: 900 }}
      onPointerMove={(e) => { if (reduce) return; const r = e.currentTarget.getBoundingClientRect(); ry.set(((e.clientX - r.left) / r.width - 0.5) * max * 2); rx.set(-((e.clientY - r.top) / r.height - 0.5) * max * 2); }}
      onPointerLeave={() => { rx.set(0); ry.set(0); }}>{children}</motion.div>
  );
}

/** Thin teal bar showing how far down the page you are. */
export function ScrollProgress() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 140, damping: 28, restDelta: 0.001 });
  return <motion.div className="scroll-progress" style={{ scaleX }} aria-hidden />;
}

/** Infinite horizontal ticker. */
export function Marquee({ children, speed = 40, className }: { children: ReactNode; speed?: number; className?: string }) {
  return (
    <div className={`marquee ${className || ""}`} style={{ ["--speed" as string]: `${speed}s` }}>
      <div className="marquee-track">{children}</div>
      <div className="marquee-track" aria-hidden>{children}</div>
    </div>
  );
}

/** Page-level fade/slide used by the shell. */
export function PageTransition({ pathKey, children }: { pathKey: string; children: ReactNode }) {
  const reduce = useReducedMotion();
  return <motion.div key={pathKey} initial={reduce ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}>{children}</motion.div>;
}
export function Cursor() { return null; }
