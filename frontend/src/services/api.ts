import axios, { AxiosError } from "axios";
import type {
  AnalyzeResponse,
  ApiErrorDetail,
  BugsResponse,
  ChatRequest,
  CodeRequest,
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
  const detail = error.response?.data as ApiErrorDetail | string | undefined;

  if (typeof detail === "string") {
    return detail;
  }

  if (detail?.error?.message) {
    return detail.error.message;
  }

  if (typeof (detail as { detail?: unknown })?.detail === "string") {
    return (detail as { detail: string }).detail;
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
};
