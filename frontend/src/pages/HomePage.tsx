import { motion } from "framer-motion";
import { useMemo, useRef, useState } from "react";
import { FiArrowRight, FiCpu, FiMessageCircle, FiZap } from "react-icons/fi";
import { useInView } from "react-intersection-observer";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSkeleton } from "../components/common/LoadingSkeleton";
import { CodeEditor } from "../components/editor/CodeEditor";
import { EditorPreview } from "../components/editor/EditorPreview";
import { LanguageSelector } from "../components/editor/LanguageSelector";
import { ResultsPanel } from "../components/results/ResultsPanel";
import { useAnalysis } from "../hooks/useAnalysis";

const starterCode = `def total_active_users(users):
    total = 0
    for user in users:
        if user["active"] == True:
            total = total + 1
    return total`;

export function HomePage() {
  const [code, setCode] = useState(starterCode);
  const [language, setLanguage] = useState("python");
  const { data, loading, error, analyze, setError } = useAnalysis();
  const resultRef = useRef<HTMLElement | null>(null);
  const { ref, inView } = useInView({ threshold: 0.15, triggerOnce: true });

  const previousAnalysis = useMemo(() => {
    if (!data) return "";
    return [
      data.explanation.summary,
      data.optimization.complexity_comparison?.verdict,
      data.optimization.difficulty_level,
    ]
      .filter(Boolean)
      .join("\n");
  }, [data]);

  async function handleAnalyze() {
    const response = await analyze({ code, language });
    if (response) {
      window.setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 80);
    }
  }

  return (
    <>
      <section className="grid min-h-[calc(100vh-6rem)] items-center gap-10 pt-16 lg:grid-cols-[1.02fr_0.98fr]">
        <motion.div initial={{ opacity: 0, y: 28 }} animate={{ opacity: 1, y: 0 }}>
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-moss-300/20 bg-moss-300/10 px-3 py-2 text-sm text-moss-50 backdrop-blur-xl">
            <FiZap className="text-moss-100" />
            Backend-connected AI code mentor
          </div>
          <h1 className="max-w-3xl text-5xl font-semibold leading-tight tracking-normal text-white md:text-7xl">
            Learn, Debug and Improve Code with AI
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-8 text-white/65">
            AI-powered code analysis, optimization and mentorship in one place.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <a
              href="#analyze"
              className="inline-flex items-center gap-2 rounded-full bg-moss-100 px-6 py-3 font-semibold text-black shadow-glow transition hover:bg-white"
            >
              Analyze Code
              <FiArrowRight />
            </a>
            <a
              href="#chat"
              className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/10 px-6 py-3 font-semibold text-white backdrop-blur-xl transition hover:border-moss-300/40"
            >
              <FiMessageCircle />
              Start Chat
            </a>
          </div>
        </motion.div>
        <EditorPreview />
      </section>

      <section id="analyze" ref={ref} className="py-16">
        <motion.div
          initial={{ opacity: 0, y: 32 }}
          animate={inView ? { opacity: 1, y: 0 } : undefined}
          className="grid gap-6 lg:grid-cols-[0.92fr_1.08fr]"
        >
          <div className="glass-panel rounded-3xl p-6">
            <p className="mb-3 text-xs uppercase tracking-[0.3em] text-moss-100/70">
              Main analysis flow
            </p>
            <h2 className="text-3xl font-semibold text-white">Paste code and analyze in place.</h2>
            <p className="mt-4 text-sm leading-7 text-white/60">
              The homepage calls the backend `/api/analyze` route and renders `response.explanation`
              plus the returned feature sections directly below this editor.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-4">
              <LanguageSelector value={language} onChange={setLanguage} />
              <button
                type="button"
                onClick={handleAnalyze}
                disabled={loading || !code.trim() || !language.trim()}
                className="inline-flex items-center gap-2 rounded-full bg-moss-100 px-6 py-3 font-semibold text-black shadow-glow transition hover:bg-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                <FiCpu />
                {loading ? "Analyzing..." : "Analyze"}
              </button>
            </div>
            {previousAnalysis ? (
              <p className="mt-5 rounded-2xl border border-moss-300/20 bg-moss-300/10 p-4 text-sm text-moss-50/80">
                Latest analysis context is available to the mentor chat below.
              </p>
            ) : null}
          </div>
          <CodeEditor value={code} language={language} onChange={setCode} />
        </motion.div>
      </section>

      <section ref={resultRef} className="py-10">
        {error ? <ErrorAlert message={error} onRetry={() => void handleAnalyze().catch((err) => setError(err instanceof Error ? err.message : "Analysis failed."))} /> : null}
        <div className="mt-6">
          {loading ? <LoadingSkeleton /> : <ResultsPanel result={data} language={language} />}
        </div>
      </section>

      <section id="about" className="py-16">
        <div className="glass-panel rounded-3xl p-8">
          <p className="mb-3 text-xs uppercase tracking-[0.3em] text-moss-100/70">About</p>
          <h2 className="text-3xl font-semibold text-white">Built around your FastAPI backend.</h2>
          <p className="mt-4 max-w-3xl text-sm leading-7 text-white/65">
            This interface keeps backend schemas as the source of truth: code requests use
            `language` and `code`, analysis renders the returned `explanation`, `bugs`,
            `optimization`, and `interview_questions`, and chat sends the backend-supported
            `message`, `currentCode`, `language`, and `previousAnalysis` fields.
          </p>
        </div>
      </section>
    </>
  );
}
