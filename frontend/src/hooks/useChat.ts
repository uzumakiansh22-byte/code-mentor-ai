import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { codeMentorApi } from "../services/api";
import { dispatchNewChatEvent } from "../utils/chatEvents";
import { useAuth } from "./useAuth";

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
  persisted?: boolean;
  loaded?: boolean;
}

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
    persisted: false,
    loaded: true,
  };
}

export function useChat() {
  const { user } = useAuth();
  const [sessions, setSessions] = useState<ChatSession[]>(() => [createSession()]);
  const [activeId, setActiveId] = useState<string | undefined>(() => undefined);
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestGeneration = useRef(0);

  // Sync conversations from Supabase when user signs in; reset cleanly when signed out.
  useEffect(() => {
    let cancelled = false;
    if (!user) {
      const guest = createSession();
      setSessions([guest]);
      setActiveId(guest.id);
      setHistoryLoading(false);
      return;
    }

    const syncGeneration = requestGeneration.current;
    setHistoryLoading(true);
    setError(null);
    codeMentorApi
      .listConversations()
      .then(({ conversations }) => {
        if (cancelled || requestGeneration.current !== syncGeneration) return;
        if (!conversations.length) {
          const fresh = createSession();
          setSessions([fresh]);
          setActiveId(fresh.id);
          return;
        }
        const mapped: ChatSession[] = conversations.map((c) => ({
          id: c.id,
          title: c.title,
          messages: [],
          updatedAt: c.updated_at,
          persisted: true,
          loaded: false,
        }));
        setSessions(mapped);
        setActiveId(mapped[0].id);
      })
      .catch((err) => {
        if (cancelled || requestGeneration.current !== syncGeneration) return;
        setError(err instanceof Error ? err.message : "Could not load saved conversations.");
        const fallback = createSession();
        setSessions([fallback]);
        setActiveId(fallback.id);
      })
      .finally(() => {
        if (!cancelled && requestGeneration.current === syncGeneration) setHistoryLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [user]);

  const activeSession = useMemo(
    () => sessions.find((session) => session.id === activeId) ?? sessions[0],
    [activeId, sessions],
  );

  // Lazily fetch messages when a persisted conversation is selected.
  useEffect(() => {
    if (!user || !activeSession?.persisted || activeSession.loaded) return;
    let cancelled = false;
    const targetId = activeSession.id;
    const loadGeneration = requestGeneration.current;
    setHistoryLoading(true);
    codeMentorApi
      .listMessages(targetId)
      .then(({ messages }) => {
        if (cancelled || requestGeneration.current !== loadGeneration) return;
        setSessions((current) =>
          current.map((s) =>
            s.id === targetId
              ? {
                  ...s,
                  loaded: true,
                  messages: messages.map((m) => ({
                    id: m.id,
                    role: m.role,
                    content: m.content,
                    createdAt: m.created_at,
                  })),
                }
              : s,
          ),
        );
      })
      .catch((err) => {
        if (!cancelled && requestGeneration.current === loadGeneration) {
          setError(err instanceof Error ? err.message : "Could not load conversation messages.");
        }
      })
      .finally(() => {
        if (!cancelled && requestGeneration.current === loadGeneration) setHistoryLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [activeSession?.id, activeSession?.loaded, activeSession?.persisted, user]);

  const newChat = useCallback(() => {
    requestGeneration.current += 1;
    const session = createSession();
    setSessions((current) => [session, ...current]);
    setActiveId(session.id);
    setLoading(false);
    setHistoryLoading(false);
    setError(null);
    dispatchNewChatEvent();
  }, []);

  const renameChat = useCallback(
    async (id: string, nextTitle: string) => {
      const title = nextTitle.trim();
      if (!title) {
        const message = "Conversation title cannot be empty.";
        setError(message);
        throw new Error(message);
      }

      const target = sessions.find((session) => session.id === id);
      if (!target) return;

      try {
        const saved = user && target.persisted
          ? (await codeMentorApi.renameConversation(id, title)).conversation
          : null;
        const savedTitle = saved?.title ?? title;
        setSessions((current) =>
          current.map((session) =>
            session.id === id ? { ...session, title: savedTitle } : session,
          ),
        );
        setError(null);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Could not rename conversation.";
        setError(message);
        throw err;
      }
    },
    [sessions, user],
  );

  const deleteChat = useCallback(
    async (id: string) => {
      const target = sessions.find((s) => s.id === id);
      if (!target) return;
      setError(null);

      if (user && target.persisted) {
        try {
          await codeMentorApi.deleteConversation(id);
        } catch (err) {
          setError(err instanceof Error ? err.message : "Could not delete conversation.");
          return;
        }
      }

      setSessions((current) => {
        const remaining = current.filter((s) => s.id !== id);
        if (!remaining.length) {
          const fresh = createSession();
          setActiveId(fresh.id);
          return [fresh];
        }
        if (activeId === id) {
          setActiveId(remaining[0].id);
        }
        return remaining;
      });
    },
    [activeId, sessions, user],
  );

  const sendMessage = useCallback(
    async (
      message: string,
      context?: { code?: string; language?: string; previousAnalysis?: string },
    ) => {
      const trimmed = message.trim();
      if (!trimmed || !activeSession) return;

      const generation = requestGeneration.current;
      const isCurrentRequest = () => requestGeneration.current === generation;
      const now = new Date().toISOString();
      let targetSessionId = activeSession.id;
      let isPersisted = Boolean(activeSession.persisted);
      const isFirstMessage = activeSession.messages.length === 0;
      const derivedTitle = trimmed.slice(0, 42);

      const userMessage: ChatMessage = {
        id: createId(),
        role: "user",
        content: trimmed,
        createdAt: now,
      };

      setError(null);
      setLoading(true);

      // For signed-in users, ensure a persisted conversation exists before calling /api/chat.
      if (user && !isPersisted) {
        try {
          const { conversation } = await codeMentorApi.createConversation(derivedTitle);
          if (!isCurrentRequest()) {
            await codeMentorApi.deleteConversation(conversation.id).catch(() => undefined);
            return;
          }
          const oldId = targetSessionId;
          targetSessionId = conversation.id;
          isPersisted = true;
          setSessions((current) =>
            current.map((session) =>
              session.id === oldId
                ? {
                    ...session,
                    id: conversation.id,
                    title: conversation.title,
                    persisted: true,
                    loaded: true,
                    messages: [...session.messages, userMessage],
                    updatedAt: conversation.updated_at,
                  }
                : session,
            ),
          );
          setActiveId(conversation.id);
        } catch (err) {
          if (!isCurrentRequest()) return;
          setError(err instanceof Error ? err.message : "Could not create saved conversation.");
          setLoading(false);
          return;
        }
      } else {
        setSessions((current) =>
          current.map((session) =>
            session.id === targetSessionId
              ? {
                  ...session,
                  title: isFirstMessage ? derivedTitle : session.title,
                  messages: [...session.messages, userMessage],
                  updatedAt: now,
                }
              : session,
          ),
        );
        if (user && isPersisted && isFirstMessage) {
          void codeMentorApi.renameConversation(targetSessionId, derivedTitle).catch(() => undefined);
        }
      }

      try {
        const response = await codeMentorApi.mentorChat({
          message: trimmed,
          currentCode: context?.code,
          language: context?.language,
          previousAnalysis: context?.previousAnalysis,
          conversationId: user && isPersisted ? targetSessionId : undefined,
        });

        if (!isCurrentRequest()) return;

        const assistantMessage: ChatMessage = {
          id: createId(),
          role: "assistant",
          content: response.data.reply,
          createdAt: new Date().toISOString(),
        };

        setSessions((current) =>
          current.map((session) =>
            session.id === targetSessionId
              ? {
                  ...session,
                  messages: [...session.messages, assistantMessage],
                  updatedAt: assistantMessage.createdAt,
                }
              : session,
          ),
        );
      } catch (err) {
        if (!isCurrentRequest()) return;
        const messageText = err instanceof Error ? err.message : "Mentor chat failed.";
        setError(messageText);
      } finally {
        if (isCurrentRequest()) setLoading(false);
      }
    },
    [activeSession, user],
  );

  return {
    sessions,
    activeSession,
    activeId: activeSession?.id,
    setActiveId,
    newChat,
    renameChat,
    deleteChat,
    sendMessage,
    loading,
    historyLoading,
    error,
    isAuthenticated: Boolean(user),
  };
}
