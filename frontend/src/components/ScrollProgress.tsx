import { motion, useScroll, useSpring } from "framer-motion";

/** Thin brand-coloured reading progress line fixed to the top of public pages. */
export function ScrollProgress() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 140, damping: 28, restDelta: 0.001 });
  return <motion.i className="sp" style={{ scaleX }} aria-hidden />;
}
