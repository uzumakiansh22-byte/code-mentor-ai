import { motion, useScroll, useTransform } from "framer-motion";

export function AmbientBackground() {
  const { scrollYProgress } = useScroll();
  const slow = useTransform(scrollYProgress, [0, 1], [0, -140]);
  const fast = useTransform(scrollYProgress, [0, 1], [0, -260]);

  return (
    <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden bg-carbon">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_0%,rgba(180,255,85,0.18),transparent_32%),linear-gradient(180deg,#070907_0%,#0b100b_48%,#050705_100%)]" />
      <motion.div
        style={{ y: slow }}
        className="absolute -left-28 top-16 h-96 w-96 rounded-full bg-moss-300/20 blur-3xl"
      />
      <motion.div
        style={{ y: fast }}
        className="absolute right-0 top-64 h-[32rem] w-[32rem] rounded-full bg-lime-400/10 blur-3xl"
      />
      <div className="absolute inset-0 opacity-30 [background-image:radial-gradient(rgba(213,255,128,0.26)_1px,transparent_1px)] [background-size:28px_28px]" />
      <div className="absolute inset-x-0 bottom-0 h-96 bg-[radial-gradient(ellipse_at_bottom,rgba(125,180,45,0.22),transparent_65%)]" />
      <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.025)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.025)_1px,transparent_1px)] bg-[size:72px_72px] [mask-image:linear-gradient(to_bottom,transparent,black_20%,black_75%,transparent)]" />
    </div>
  );
}
