export interface CodeRequest {
  language: string;
  code: string;
}

export interface ServiceEnvelope<TData> {
  success: boolean;
  service: string;
  action: string;
  language: string;
  data: TData;
}

export interface ExplanationData {
  summary: string;
  how_it_works: string;
  key_concepts: string[];
  tips: string[];
}

export interface Finding {
  tool: string;
  line?: number | null;
  column?: number | null;
  message: string;
  rule: string;
  severity: string;
}

export interface BugsResponse {
  bugs: Finding[];
  security: Finding[];
  style: Finding[];
}

export interface Improvement {
  title: string;
  description: string;
  impact: "high" | "medium" | "low" | string;
}

export interface ComplexityProfile {
  time: string;
  space: string;
  notes: string;
}

export interface ComplexityComparison {
  original: ComplexityProfile;
  optimized: ComplexityProfile;
  verdict: string;
}

export interface OptimizationData {
  optimized_code: string;
  difficulty_level: "Easy" | "Medium" | "Hard" | string;
  flowchart_syntax: string;
  improvements: Improvement[];
  complexity_comparison: ComplexityComparison;
}

export interface InterviewQuestion {
  question: string;
  difficulty: "easy" | "medium" | "hard" | string;
  answer: string;
}

export interface InterviewQuestionsData {
  success?: boolean;
  count?: number;
  questions: InterviewQuestion[];
  error?: string;
}

export interface AnalyzeResponse {
  success?: boolean;
  partial?: boolean;
  data?: {
    analysis?: BugsResponse;
    explanation?: ExplanationData;
    interview?: InterviewQuestionsData;
    optimization?: OptimizationData;
  };
  errors?: {
    analysis?: string;
    ai?: string;
  };
  providers?: {
    ai?: "success" | "failed" | "skipped" | string;
    analyzer?: "success" | "failed" | string;
  };
  explanation: ExplanationData;
  bugs: BugsResponse;
  optimization: OptimizationData;
  interview_questions: InterviewQuestionsData;
  saved_analysis_id?: string;
}

export interface ChatRequest {
  message: string;
  currentCode?: string;
  language?: string;
  previousAnalysis?: string;
  conversationId?: string;
}

export interface MentorChatData {
  reply: string;
  follow_up_questions: string[];
  resources: string[];
  mode: "code_context" | "general" | string;
}

export interface ConversationRecord {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessageRecord {
  id: string;
  conversation_id: string;
  user_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface CodeAnalysisRecord {
  id: string;
  user_id: string;
  analysis_type: "full" | "explain" | "debug" | "optimize" | "interview" | string;
  programming_language: string;
  input_code: string;
  result: AnalyzeResponse;
  created_at: string;
}

export type OptimizeResponse = ServiceEnvelope<OptimizationData>;
export type MentorChatResponse = ServiceEnvelope<MentorChatData> & {
  conversation_id?: string;
};

export interface ApiErrorDetail {
  success?: boolean;
  service?: string;
  error?: {
    code?: string;
    message?: string;
    details?: Record<string, unknown>;
  };
}
