import axios, { AxiosError } from "axios";
import { supabase } from "../lib/supabase";
import type {
  AnalyzeResponse,
  ApiErrorDetail,
  BugsResponse,
  ChatMessageRecord,
  ChatRequest,
  CodeAnalysisRecord,
  CodeRequest,
  ConversationRecord,
  MentorChatResponse,
  OptimizeResponse,
} from "../types/api";

const baseURL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export const api = axios.create({
  baseURL: `${baseURL.replace(/\/$/, "")}/api`,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 120000,
});

api.interceptors.request.use(async (config) => {
  if (supabase) {
    const { data } = await supabase.auth.getSession();
    const token = data.session?.access_token;
    if (token) {
      config.headers = config.headers ?? {};
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export class BackendApiError extends Error {
  status?: number;
  detail?: ApiErrorDetail | unknown;

  constructor(message: string, status?: number, detail?: ApiErrorDetail | unknown) {
    super(message);
    this.name = "BackendApiError";
    this.status = status;
    this.detail = detail;
  }
}

function getBackendMessage(error: AxiosError): string {
  const data = error.response?.data as (ApiErrorDetail & { detail?: ApiErrorDetail | string }) | string | undefined;

  if (typeof data === "string") {
    return data;
  }

  if (data?.error?.message) {
    return data.error.message;
  }

  if (typeof data?.detail === "string") {
    return data.detail;
  }

  if (data?.detail && typeof data.detail === "object" && data.detail.error?.message) {
    return data.detail.error.message;
  }

  return error.message;
}

async function request<T>(call: Promise<{ data: T }>): Promise<T> {
  try {
    const response = await call;
    return response.data;
  } catch (error) {
    if (axios.isAxiosError(error)) {
      throw new BackendApiError(
        getBackendMessage(error),
        error.response?.status,
        error.response?.data,
      );
    }
    throw error;
  }
}

export const codeMentorApi = {
  analyze(payload: CodeRequest) {
    return request<AnalyzeResponse>(api.post("/analyze", payload));
  },

  optimize(payload: CodeRequest) {
    return request<OptimizeResponse>(api.post("/optimize", payload));
  },

  mentorChat(payload: ChatRequest) {
    return request<MentorChatResponse>(api.post("/chat", payload));
  },

  bugs(payload: CodeRequest) {
    return request<BugsResponse>(api.post("/bugs", payload));
  },

  listConversations() {
    return request<{ success: boolean; conversations: ConversationRecord[] }>(
      api.get("/conversations"),
    );
  },

  createConversation(title = "New mentor chat") {
    return request<{ success: boolean; conversation: ConversationRecord }>(
      api.post("/conversations", { title }),
    );
  },

  renameConversation(conversationId: string, title: string) {
    return request<{ success: boolean; conversation: ConversationRecord }>(
      api.patch(`/conversations/${conversationId}`, { title }),
    );
  },

  deleteConversation(conversationId: string) {
    return request<{ success: boolean; deleted: boolean; id: string }>(
      api.delete(`/conversations/${conversationId}`),
    );
  },

  listMessages(conversationId: string) {
    return request<{ success: boolean; messages: ChatMessageRecord[] }>(
      api.get(`/conversations/${conversationId}/messages`),
    );
  },

  listAnalyses(limit = 20) {
    return request<{ success: boolean; analyses: CodeAnalysisRecord[] }>(
      api.get(`/history/analyses?limit=${limit}`),
    );
  },

  deleteAnalysis(analysisId: string) {
    return request<{ success: boolean; deleted: boolean; id: string }>(
      api.delete(`/history/analyses/${analysisId}`),
    );
  },
};
