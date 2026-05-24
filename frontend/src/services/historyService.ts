import type { ChatSession } from "../hooks/useChat";

const CHAT_HISTORY_KEY = "codementor.chat.sessions";

export const historyService = {
  loadChats(): ChatSession[] {
    const raw = localStorage.getItem(CHAT_HISTORY_KEY);
    if (!raw) return [];
    try {
      return JSON.parse(raw) as ChatSession[];
    } catch {
      return [];
    }
  },

  saveChats(sessions: ChatSession[]) {
    localStorage.setItem(CHAT_HISTORY_KEY, JSON.stringify(sessions));
  },

  clearChats() {
    localStorage.removeItem(CHAT_HISTORY_KEY);
  },
};
