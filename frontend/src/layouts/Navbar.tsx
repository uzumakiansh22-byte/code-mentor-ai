import { motion } from "framer-motion";
import { FiArrowRight, FiCode, FiLogOut, FiUser } from "react-icons/fi";
import { useAuth } from "../hooks/useAuth";

const links = [
  { label: "Analyze", href: "#analyze" },
  { label: "Optimize", href: "#features" },
  { label: "Chat", href: "#chat" },
  { label: "About", href: "#about" },
];

export function Navbar() {
  const { user, openModal, signOut } = useAuth();
  const displayName = user?.user_metadata?.username || user?.email?.split("@")[0] || "Account";

  return (
    <motion.header
      initial={{ opacity: 0, y: -18 }}
      animate={{ opacity: 1, y: 0 }}
      className="sticky top-4 z-40 mx-auto w-[min(1180px,calc(100%-1.5rem))]"
    >
      <nav className="flex items-center justify-between gap-3 rounded-full border border-white/10 bg-black/35 px-4 py-3 shadow-glass backdrop-blur-2xl">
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
        <div className="flex items-center gap-2">
          {user ? (
            <button
              type="button"
              onClick={() => void signOut()}
              title={`Signed in as ${user.email}`}
              className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/10 px-4 py-2 text-sm text-white/85 transition hover:border-moss-300/40 hover:text-white"
            >
              <FiUser className="text-moss-100" />
              <span className="hidden max-w-[110px] truncate sm:inline">{displayName}</span>
              <FiLogOut className="text-xs text-white/60" />
            </button>
          ) : (
            <button
              type="button"
              onClick={openModal}
              className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/10 px-4 py-2 text-sm text-white/85 transition hover:border-moss-300/40 hover:text-white"
            >
              <FiUser className="text-moss-100" />
              <span className="hidden sm:inline">Sign In</span>
            </button>
          )}
          <a
            href="#analyze"
            className="group inline-flex items-center gap-2 rounded-full bg-moss-100 px-5 py-2 text-sm font-semibold text-black shadow-glow transition hover:bg-white"
          >
            Analyze Code
            <FiArrowRight className="transition group-hover:translate-x-0.5" />
          </a>
        </div>
      </nav>
    </motion.header>
  );
}
