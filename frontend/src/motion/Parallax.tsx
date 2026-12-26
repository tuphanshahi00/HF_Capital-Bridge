import { motion, useReducedMotion, useScroll, useSpring, useTransform } from "framer-motion";
import { useEffect, useRef, useState, type ReactNode } from "react";

/**
 * Image layer that drifts while its section scrolls past. The drift runs on the compositor through CSS scroll-driven
 * animation (no JavaScript per frame, see parallax.css `.px-bg img`); browsers without it simply show a still image.
 * The image is fetched and decoded shortly before it nears the viewport, so painting it never blocks scrolling.
 */
export function ParallaxBg({ src, speed = 12, className = "", position = "center", scale = 1, alt = "", eager = false }: { eager?: boolean; src: string; speed?: number; className?: string; position?: string; scale?: number; alt?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(eager);
  useEffect(() => {
    if (eager || ready) return;
    const el = ref.current; if (!el) return;
    const wide = window.innerWidth > 1280 ? "1920" : "1280";
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      const im = new Image(); im.src = `${src}-${wide}.webp`;
      const done = () => setReady(true);
      (im.decode ? im.decode() : Promise.resolve()).then(done, done);
    }, { rootMargin: "1800px 0px 1800px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, [eager, ready, src]);
  return (
    <div ref={ref} className={`px-bg ${className}`} aria-hidden style={{ ["--px" as string]: `${speed}%`, ["--ps" as string]: scale }}>
      {ready && <img className="px-img" src={`${src}-1280.webp`} srcSet={`${src}-1280.webp 1280w, ${src}-1920.webp 1920w`} sizes="100vw" alt={alt} decoding="async" fetchPriority={eager ? "high" : "auto"} draggable={false}
        style={{ objectPosition: position, top: `${-speed}%`, height: `${100 + speed * 2}%` }} />}
    </div>
  );
}

/** Wrapper that moves its content vertically at `speed` x the scroll distance (negative = rises faster). */
export function ParallaxItem({ children, speed = -0.15, className = "" }: { children: ReactNode; speed?: number; className?: string; }) {
  const calm = useReducedMotion();
  const { scrollY } = useScroll();
  const smooth = useSpring(scrollY, { stiffness: 120, damping: 30, mass: 0.4 });
  const y = useTransform(smooth, (v) => (calm ? 0 : Math.max(-400, Math.min(400, v * speed))));
  return <motion.div className={className} style={{ y }}>{children}</motion.div>;
}

/** Large text band that slides sideways as the page scrolls (CSS scroll-driven; static where unsupported). */
export function ScrollText({ text, className = "" }: { text: string; className?: string }) {
  const row = Array.from({ length: 4 }, () => text).join("   \u00b7   ");
  return (
    <div className={`scrolltext ${className}`} aria-hidden>
      <div className="scrolltext-row" data-text={row} />
    </div>
  );
}
