import { useCallback, useEffect, useMemo, useState } from "react";
import { codeMentorApi } from "../services/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
}

export interface ChatSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  updatedAt: string;
}

const STORAGE_KEY = "codementor.chat.sessions";

function createId() {
  return crypto.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function createSession(): ChatSession {
  const now = new Date().toISOString();
  return {
    id: createId(),
    title: "New mentor chat",
    messages: [],
    updatedAt: now,
  };
}

export function useChat() {
  const [sessions, setSessions] = useState<ChatSession[]>(() => {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [createSession()];
    try {
      const parsed = JSON.parse(raw) as ChatSession[];
      return parsed.length ? parsed : [createSession()];
    } catch {
      return [createSession()];
    }
  });
  const [activeId, setActiveId] = useState(sessions[0]?.id);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
  }, [sessions]);

  const activeSession = useMemo(
    () => sessions.find((session) => session.id === activeId) ?? sessions[0],
    [activeId, sessions],
  );

  const newChat = useCallback(() => {
    const session = createSession();
    setSessions((current) => [session, ...current]);
    setActiveId(session.id);
  }, []);

  const sendMessage = useCallback(
    async (
      message: string,
      context?: { code?: string; language?: string; previousAnalysis?: string },
    ) => {
      if (!message.trim() || !activeSession) return;

      const now = new Date().toISOString();
      const userMessage: ChatMessage = {
        id: createId(),
        role: "user",
        content: message.trim(),
        createdAt: now,
      };

      setError(null);
      setLoading(true);
      setSessions((current) =>
        current.map((session) =>
          session.id === activeSession.id
            ? {
                ...session,
                title:
                  session.messages.length === 0
                    ? message.trim().slice(0, 42)
                    : session.title,
                messages: [...session.messages, userMessage],
                updatedAt: now,
              }
            : session,
        ),
      );

      try {
        const response = await codeMentorApi.mentorChat({
          message: message.trim(),
          currentCode: context?.code,
          language: context?.language,
          previousAnalysis: context?.previousAnalysis,
        });

        const assistantMessage: ChatMessage = {
          id: createId(),
          role: "assistant",
          content: response.data.reply,
          createdAt: new Date().toISOString(),
        };

        setSessions((current) =>
          current.map((session) =>
            session.id === activeSession.id
              ? {
                  ...session,
                  messages: [...session.messages, assistantMessage],
                  updatedAt: assistantMessage.createdAt,
                }
              : session,
          ),
        );
      } catch (err) {
        const messageText = err instanceof Error ? err.message : "Mentor chat failed.";
        setError(messageText);
      } finally {
        setLoading(false);
      }
    },
    [activeSession],
  );

  return {
    sessions,
    activeSession,
    activeId,
    setActiveId,
    newChat,
    sendMessage,
    loading,
    error,
  };
}
