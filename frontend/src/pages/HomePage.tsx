import { motion } from "framer-motion";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { FiArrowRight, FiClock, FiCpu, FiMessageCircle, FiTrash2, FiZap } from "react-icons/fi";
import { useInView } from "react-intersection-observer";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { LoadingSkeleton } from "../components/common/LoadingSkeleton";
import { CodeEditor } from "../components/editor/CodeEditor";
import { EditorPreview } from "../components/editor/EditorPreview";
import { LanguageSelector } from "../components/editor/LanguageSelector";
import { ResultsPanel } from "../components/results/ResultsPanel";
import { useAnalysis } from "../hooks/useAnalysis";
import { useAuth } from "../hooks/useAuth";
import { codeMentorApi } from "../services/api";
import type { CodeAnalysisRecord } from "../types/api";
import { NEW_CHAT_EVENT } from "../utils/chatEvents";

const starterCode = `def total_active_users(users):
    total = 0
    for user in users:
        if user["active"] == True:
            total = total + 1
    return total`;

export function HomePage() {
  const { user } = useAuth();
  const [code, setCode] = useState(starterCode);
  const [language, setLanguage] = useState("python");
  const { data, loading, error, analyze, reset, setError } = useAnalysis();
  const [selectedHistory, setSelectedHistory] = useState<CodeAnalysisRecord | null>(null);
  const [historyItems, setHistoryItems] = useState<CodeAnalysisRecord[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [resultsKey, setResultsKey] = useState(0);
  const resultRef = useRef<HTMLElement | null>(null);
  const { ref, inView } = useInView({ threshold: 0.15, triggerOnce: true });

  const refreshHistory = useCallback(async () => {
    if (!user) {
      setHistoryItems([]);
      setHistoryError(null);
      return;
    }
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      const { analyses } = await codeMentorApi.listAnalyses(10);
      setHistoryItems(analyses);
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Could not load saved analyses.");
    } finally {
      setHistoryLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void refreshHistory();
  }, [refreshHistory]);

  useEffect(() => {
    const resetForNewChat = () => {
      setCode(starterCode);
      setLanguage("python");
      setSelectedHistory(null);
      setHistoryError(null);
      setResultsKey((current) => current + 1);
      reset();
    };
    window.addEventListener(NEW_CHAT_EVENT, resetForNewChat);
    return () => window.removeEventListener(NEW_CHAT_EVENT, resetForNewChat);
  }, [reset]);

  const activeResult = selectedHistory ? selectedHistory.result : data;
  const activeLanguage = selectedHistory ? selectedHistory.programming_language : language;

  const previousAnalysis = useMemo(() => {
    if (!activeResult) return "";
    return [
      activeResult.explanation.summary,
      activeResult.optimization.complexity_comparison?.verdict,
      activeResult.optimization.difficulty_level,
    ]
      .filter(Boolean)
      .join("\n");
  }, [activeResult]);

  async function handleAnalyze() {
    setSelectedHistory(null);
    const response = await analyze({ code, language });
    if (response) {
      if (user) {
        void refreshHistory();
      }
      window.setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 80);
    }
  }

  async function handleDeleteHistory(id: string) {
    try {
      await codeMentorApi.deleteAnalysis(id);
      setHistoryItems((current) => current.filter((item) => item.id !== id));
      if (selectedHistory?.id === id) {
        setSelectedHistory(null);
      }
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Could not delete saved analysis.");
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
          {loading ? <LoadingSkeleton /> : <ResultsPanel key={resultsKey} result={activeResult} language={activeLanguage} />}
        </div>
        {user ? (
          <div className="mt-8 glass-panel rounded-3xl p-6">
            <div className="mb-4 flex items-center justify-between gap-4">
              <div className="flex items-center gap-2 text-white">
                <FiClock className="text-moss-100" />
                <h3 className="text-lg font-semibold">Saved Analysis History</h3>
              </div>
              <button
                type="button"
                onClick={() => void refreshHistory()}
                className="rounded-full border border-white/10 bg-white/10 px-3 py-1.5 text-xs text-white/75 transition hover:border-moss-300/40 hover:text-white"
              >
                Refresh
              </button>
            </div>
            {historyError ? <ErrorAlert message={historyError} /> : null}
            {historyLoading ? (
              <p className="text-sm text-white/50">Loading saved analyses...</p>
            ) : historyItems.length ? (
              <div className="grid gap-3 md:grid-cols-2">
                {historyItems.map((item) => (
                  <div
                    key={item.id}
                    className={`flex items-start justify-between gap-3 rounded-2xl border p-4 transition ${
                      selectedHistory?.id === item.id
                        ? "border-moss-300/50 bg-moss-300/15"
                        : "border-white/10 bg-black/25 hover:border-white/20"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedHistory(item);
                        setCode(item.input_code);
                        setLanguage(item.programming_language);
                        window.setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 60);
                      }}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p className="truncate text-sm font-medium text-white">
                        {item.result?.explanation?.summary || `${item.programming_language} analysis`}
                      </p>
                      <p className="mt-1 text-xs text-white/45">
                        {item.programming_language} · {new Date(item.created_at).toLocaleString()}
                      </p>
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDeleteHistory(item.id)}
                      aria-label="Delete saved analysis"
                      className="rounded-full p-2 text-white/40 transition hover:bg-white/10 hover:text-red-300"
                    >
                      <FiTrash2 className="text-sm" />
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-white/45">No saved analyses yet. Run Analyze while signed in to save results automatically.</p>
            )}
          </div>
        ) : null}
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
