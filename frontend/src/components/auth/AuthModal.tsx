import { AnimatePresence, motion } from "framer-motion";
import { FormEvent, useState } from "react";
import { FiLock, FiMail, FiUser, FiX } from "react-icons/fi";
import { useAuth } from "../../hooks/useAuth";

export function AuthModal() {
  const { configured, modalOpen, closeModal, signIn, signUp } = useAuth();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      if (mode === "signin") {
        await signIn(email, password);
        setPassword("");
      } else {
        const result = await signUp(email, password, username);
        setPassword("");
        if (result.needsEmailConfirmation) {
          setNotice("Account created. Check your email to confirm your address before signing in.");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AnimatePresence>
      {modalOpen ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-4 backdrop-blur-md"
          onClick={closeModal}
        >
          <motion.div
            initial={{ opacity: 0, y: 18, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 12, scale: 0.98 }}
            onClick={(event) => event.stopPropagation()}
            className="glass-panel w-full max-w-md rounded-3xl p-6"
          >
            <div className="mb-5 flex items-center justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.28em] text-moss-100/70">
                  Account
                </p>
                <h2 className="mt-1 text-2xl font-semibold text-white">
                  {mode === "signin" ? "Sign in to CodeMentor" : "Create your account"}
                </h2>
              </div>
              <button
                type="button"
                onClick={closeModal}
                className="rounded-full border border-white/10 p-2 text-white/60 transition hover:text-white"
                aria-label="Close sign in dialog"
              >
                <FiX />
              </button>
            </div>

            {!configured ? (
              <div className="rounded-2xl border border-amber-300/20 bg-amber-300/10 p-4 text-sm leading-6 text-amber-50">
                Supabase Auth is not configured yet. Add <code className="text-amber-200">VITE_SUPABASE_URL</code> and{" "}
                <code className="text-amber-200">VITE_SUPABASE_ANON_KEY</code> to <code className="text-amber-200">frontend/.env</code>,
                then restart Vite. Guest mode remains fully available.
              </div>
            ) : (
              <>
                <div className="mb-5 flex gap-2 rounded-full border border-white/10 bg-black/30 p-1">
                  <button
                    type="button"
                    onClick={() => {
                      setMode("signin");
                      setError(null);
                      setNotice(null);
                    }}
                    className={`flex-1 rounded-full px-4 py-2 text-sm font-medium transition ${
                      mode === "signin" ? "bg-moss-100 text-black" : "text-white/60 hover:text-white"
                    }`}
                  >
                    Sign In
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMode("signup");
                      setError(null);
                      setNotice(null);
                    }}
                    className={`flex-1 rounded-full px-4 py-2 text-sm font-medium transition ${
                      mode === "signup" ? "bg-moss-100 text-black" : "text-white/60 hover:text-white"
                    }`}
                  >
                    Sign Up
                  </button>
                </div>

                {error ? (
                  <p className="mb-4 rounded-2xl border border-red-300/20 bg-red-500/10 p-3 text-sm text-red-100">
                    {error}
                  </p>
                ) : null}

                {notice ? (
                  <p className="mb-4 rounded-2xl border border-moss-300/25 bg-moss-300/10 p-3 text-sm text-moss-50">
                    {notice}
                  </p>
                ) : null}

                <form onSubmit={handleSubmit} className="space-y-4">
                  {mode === "signup" ? (
                    <label className="block">
                      <span className="mb-1.5 block text-xs text-white/60">Username (optional)</span>
                      <div className="flex items-center gap-2 rounded-full border border-white/10 bg-black/35 px-4 py-2.5">
                        <FiUser className="text-white/45" />
                        <input
                          type="text"
                          value={username}
                          onChange={(event) => setUsername(event.target.value)}
                          placeholder="developer"
                          minLength={2}
                          maxLength={50}
                          className="min-w-0 flex-1 bg-transparent text-sm text-white outline-none placeholder:text-white/30"
                        />
                      </div>
                    </label>
                  ) : null}

                  <label className="block">
                    <span className="mb-1.5 block text-xs text-white/60">Email</span>
                    <div className="flex items-center gap-2 rounded-full border border-white/10 bg-black/35 px-4 py-2.5">
                      <FiMail className="text-white/45" />
                      <input
                        type="email"
                        required
                        value={email}
                        onChange={(event) => setEmail(event.target.value)}
                        placeholder="you@example.com"
                        className="min-w-0 flex-1 bg-transparent text-sm text-white outline-none placeholder:text-white/30"
                      />
                    </div>
                  </label>

                  <label className="block">
                    <span className="mb-1.5 block text-xs text-white/60">Password</span>
                    <div className="flex items-center gap-2 rounded-full border border-white/10 bg-black/35 px-4 py-2.5">
                      <FiLock className="text-white/45" />
                      <input
                        type="password"
                        required
                        minLength={6}
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        placeholder="At least 6 characters"
                        className="min-w-0 flex-1 bg-transparent text-sm text-white outline-none placeholder:text-white/30"
                      />
                    </div>
                  </label>

                  <button
                    type="submit"
                    disabled={submitting}
                    className="w-full rounded-full bg-moss-100 px-5 py-3 text-sm font-semibold text-black shadow-glow transition hover:bg-white disabled:opacity-50"
                  >
                    {submitting
                      ? "Please wait..."
                      : mode === "signin"
                        ? "Sign In"
                        : "Create Account"}
                  </button>
                </form>
              </>
            )}
          </motion.div>
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}
