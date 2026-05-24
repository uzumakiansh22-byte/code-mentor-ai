import { motion } from "framer-motion";
import { useState } from "react";
import { FiActivity, FiCpu, FiGitBranch, FiHelpCircle, FiShield } from "react-icons/fi";
import type {
  AnalyzeResponse,
  BugsResponse,
  ComplexityComparison,
  Finding,
  InterviewQuestionsData,
  OptimizationData,
} from "../../types/api";
import { CodeBlock } from "./CodeBlock";

interface ResultsPanelProps {
  result: AnalyzeResponse | null;
  language?: string;
}

const cards = [
  { id: "bugs", label: "Bug Detection", icon: FiShield },
  { id: "optimization", label: "Optimization", icon: FiCpu },
  { id: "complexity", label: "Complexity Analysis", icon: FiActivity },
  { id: "flowchart", label: "Flowchart", icon: FiGitBranch },
  { id: "interview", label: "Interview Questions", icon: FiHelpCircle },
] as const;

type CardId = (typeof cards)[number]["id"];

function Badge({ children }: { children: string }) {
  return (
    <span className="inline-flex rounded-full border border-moss-300/20 bg-moss-300/10 px-3 py-1 text-xs font-medium text-moss-50">
      {children}
    </span>
  );
}

function EmptyState({ label }: { label: string }) {
  return <p className="rounded-2xl border border-white/10 bg-white/[0.04] p-4 text-sm text-white/45">{label}</p>;
}

function SectionError({ message }: { message?: string }) {
  return (
    <p className="rounded-2xl border border-amber-300/20 bg-amber-300/10 p-4 text-sm leading-6 text-amber-50">
      Could not generate this section right now{message ? `: ${message}` : "."}
    </p>
  );
}

function TextList({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;

  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-4">
      <h4 className="mb-3 text-sm font-semibold text-white">{title}</h4>
      <ul className="space-y-2">
        {items.map((item, index) => (
          <li key={`${title}-${index}`} className="flex gap-3 text-sm leading-6 text-white/68">
            <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-moss-100" />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function FindingList({ title, findings }: { title: string; findings: Finding[] }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h4 className="font-semibold text-white">{title}</h4>
        <Badge>{`${findings.length} found`}</Badge>
      </div>
      {findings.length ? (
        <div className="space-y-3">
          {findings.map((finding, index) => (
            <div key={`${finding.tool}-${finding.rule}-${index}`} className="rounded-xl border border-white/10 bg-black/20 p-4">
              <div className="mb-2 flex flex-wrap gap-2">
                <Badge>{finding.tool}</Badge>
                {finding.severity ? <Badge>{finding.severity}</Badge> : null}
                {finding.rule ? <Badge>{finding.rule}</Badge> : null}
                {finding.line ? <Badge>{`line ${finding.line}`}</Badge> : null}
              </div>
              <p className="text-sm leading-6 text-white/72">{finding.message}</p>
            </div>
          ))}
        </div>
      ) : (
        <EmptyState label="No findings returned by the backend for this category." />
      )}
    </div>
  );
}

function BugsSection({ bugs }: { bugs: BugsResponse }) {
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <FindingList title="Bugs" findings={bugs.bugs} />
      <FindingList title="Security" findings={bugs.security} />
      <FindingList title="Style" findings={bugs.style} />
    </div>
  );
}

function OptimizationSection({
  optimization,
  language,
}: {
  optimization: OptimizationData;
  language: string;
}) {
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2">
        <Badge>{`Difficulty: ${optimization.difficulty_level}`}</Badge>
      </div>
      {optimization.improvements.length ? (
        <div className="grid gap-4 md:grid-cols-2">
          {optimization.improvements.map((item, index) => (
            <div key={`${item.title}-${index}`} className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
              <div className="mb-3 flex items-center justify-between gap-3">
                <h4 className="font-semibold text-white">{item.title}</h4>
                <Badge>{item.impact}</Badge>
              </div>
              <p className="text-sm leading-6 text-white/68">{item.description}</p>
            </div>
          ))}
        </div>
      ) : (
        <EmptyState label="No optimization suggestions returned by the backend." />
      )}
      {optimization.optimized_code ? (
        <CodeBlock code={optimization.optimized_code} language={language} title="Optimized code" />
      ) : null}
    </div>
  );
}

function ComplexitySection({ complexity }: { complexity: ComplexityComparison }) {
  const rows = [
    { title: "Original", value: complexity.original },
    { title: "Optimized", value: complexity.optimized },
  ];

  return (
    <div className="space-y-5">
      <div className="grid gap-4 md:grid-cols-2">
        {rows.map((row) => (
          <div key={row.title} className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
            <h4 className="mb-4 text-lg font-semibold text-white">{row.title}</h4>
            <div className="mb-4 flex flex-wrap gap-2">
              <Badge>{`Time: ${row.value.time}`}</Badge>
              <Badge>{`Space: ${row.value.space}`}</Badge>
            </div>
            <p className="text-sm leading-6 text-white/68">{row.value.notes || "No notes returned."}</p>
          </div>
        ))}
      </div>
      {complexity.verdict ? (
        <div className="rounded-2xl border border-moss-300/20 bg-moss-300/10 p-5">
          <h4 className="mb-2 font-semibold text-white">Recommendation</h4>
          <p className="text-sm leading-6 text-white/72">{complexity.verdict}</p>
        </div>
      ) : null}
    </div>
  );
}

function FlowchartSection({ syntax }: { syntax: string }) {
  return syntax ? (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
      <h4 className="mb-3 font-semibold text-white">Flowchart syntax</h4>
      <p className="whitespace-pre-wrap text-sm leading-7 text-white/70">{syntax}</p>
    </div>
  ) : (
    <EmptyState label="No flowchart syntax returned by the backend." />
  );
}

function InterviewSection({ interview }: { interview: InterviewQuestionsData }) {
  return interview.questions.length ? (
    <div className="space-y-4">
      <Badge>{`${interview.count ?? interview.questions.length} questions`}</Badge>
      {interview.questions.map((item, index) => (
        <div key={`${item.question}-${index}`} className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
          <div className="mb-3 flex flex-wrap gap-2">
            <Badge>{item.difficulty}</Badge>
          </div>
          <h4 className="mb-3 font-semibold leading-7 text-white">{item.question}</h4>
          {item.answer ? (
            <p className="text-sm leading-6 text-white/65">{item.answer}</p>
          ) : null}
        </div>
      ))}
    </div>
  ) : (
    <EmptyState label={interview.error || "No interview questions returned by the backend."} />
  );
}

export function ResultsPanel({ result, language = "plaintext" }: ResultsPanelProps) {
  const [active, setActive] = useState<CardId>("bugs");

  if (!result) {
    return (
      <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-8 text-center text-white/55 backdrop-blur-xl">
        Run an analysis to see backend results here.
      </div>
    );
  }

  const interviewData = result.interview_questions ?? result.data?.interview ?? {
    success: false,
    questions: [],
    error: "No interview questions returned by the backend.",
  };

  return (
    <section className="space-y-6">
      {result.partial ? (
        <div className="rounded-3xl border border-amber-300/20 bg-amber-300/10 p-5 text-sm text-amber-50">
          Some providers failed, so CodeMentor is showing the best available results.
        </div>
      ) : null}

      <motion.div
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.2 }}
        className="rounded-3xl border border-moss-300/20 bg-white/[0.06] p-6 shadow-glass backdrop-blur-2xl"
      >
        <p className="mb-2 text-xs uppercase tracking-[0.28em] text-moss-100/70">
          Explanation
        </p>
        {result.providers?.groq === "failed" && !result.explanation.summary ? (
          <SectionError message={result.errors?.groq} />
        ) : (
          <>
            <h2 className="mb-4 text-2xl font-semibold text-white">
              {result.explanation.summary || "Backend explanation"}
            </h2>
            <p className="whitespace-pre-wrap text-sm leading-7 text-white/70">
              {result.explanation.how_it_works}
            </p>
            <div className="mt-5 grid gap-4 md:grid-cols-2">
              <TextList title="Key concepts" items={result.explanation.key_concepts} />
              <TextList title="Tips" items={result.explanation.tips} />
            </div>
          </>
        )}
      </motion.div>

      <div id="features" className="grid gap-4 md:grid-cols-5">
        {cards.map((card) => {
          const Icon = card.icon;
          const selected = active === card.id;
          return (
            <motion.button
              key={card.id}
              type="button"
              whileHover={{ y: -5, rotateX: 4 }}
              onClick={() => setActive(card.id)}
              className={`rounded-2xl border p-4 text-left transition ${
                selected
                  ? "border-moss-300/60 bg-moss-300/15 text-white shadow-glow"
                  : "border-white/10 bg-white/[0.05] text-white/70 hover:border-moss-300/30"
              }`}
            >
              <Icon className="mb-5 text-2xl text-moss-100" />
              <span className="text-sm font-semibold">{card.label}</span>
            </motion.button>
          );
        })}
      </div>

      <motion.div
        key={active}
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-3xl border border-white/10 bg-black/35 p-6 shadow-glass backdrop-blur-2xl"
      >
        <h3 className="mb-5 text-xl font-semibold text-white">
          {cards.find((card) => card.id === active)?.label}
        </h3>
        {active === "bugs" ? (
          result.providers?.analyzer === "failed" ? (
            <SectionError message={result.errors?.analysis} />
          ) : (
            <BugsSection bugs={result.bugs} />
          )
        ) : null}
        {active === "optimization" ? (
          result.providers?.openrouter === "failed" ? (
            <SectionError message={result.errors?.openrouter} />
          ) : (
            <OptimizationSection optimization={result.optimization} language={language} />
          )
        ) : null}
        {active === "complexity" ? (
          result.providers?.openrouter === "failed" ? (
            <SectionError message={result.errors?.openrouter} />
          ) : (
            <ComplexitySection complexity={result.optimization.complexity_comparison} />
          )
        ) : null}
        {active === "flowchart" ? (
          result.providers?.openrouter === "failed" ? (
            <SectionError message={result.errors?.openrouter} />
          ) : (
            <FlowchartSection syntax={result.optimization.flowchart_syntax} />
          )
        ) : null}
        {active === "interview" ? (
          result.providers?.openrouter === "failed" && !interviewData.questions.length ? (
            <SectionError message={result.errors?.openrouter} />
          ) : (
            <InterviewSection interview={interviewData} />
          )
        ) : null}
      </motion.div>
    </section>
  );
}
