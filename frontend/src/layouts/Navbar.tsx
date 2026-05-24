import { motion } from "framer-motion";
import { FiArrowRight, FiCode } from "react-icons/fi";

const links = [
  { label: "Analyze", href: "#analyze" },
  { label: "Optimize", href: "#features" },
  { label: "Chat", href: "#chat" },
  { label: "About", href: "#about" },
];

export function Navbar() {
  return (
    <motion.header
      initial={{ opacity: 0, y: -18 }}
      animate={{ opacity: 1, y: 0 }}
      className="sticky top-4 z-40 mx-auto w-[min(1180px,calc(100%-1.5rem))]"
    >
      <nav className="flex items-center justify-between rounded-full border border-white/10 bg-black/35 px-4 py-3 shadow-glass backdrop-blur-2xl">
        <a href="#" className="flex items-center gap-3 text-sm font-semibold tracking-wide text-white">
          <span className="grid h-9 w-9 place-items-center rounded-full border border-moss-300/30 bg-moss-300/10 text-moss-100 shadow-glow">
            <FiCode />
          </span>
          CodeMentor
        </a>
        <div className="hidden items-center gap-8 text-sm text-white/65 md:flex">
          {links.map((link) => (
            <a key={link.href} href={link.href} className="transition hover:text-moss-100">
              {link.label}
            </a>
          ))}
        </div>
        <a
          href="#analyze"
          className="group inline-flex items-center gap-2 rounded-full bg-moss-100 px-5 py-2 text-sm font-semibold text-black shadow-glow transition hover:bg-white"
        >
          Analyze Code
          <FiArrowRight className="transition group-hover:translate-x-0.5" />
        </a>
      </nav>
    </motion.header>
  );
}
