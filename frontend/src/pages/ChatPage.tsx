import { motion } from "framer-motion";
import { FormEvent, useEffect, useRef, useState } from "react";
import { FiChevronLeft, FiSend } from "react-icons/fi";
import { ChatSidebar } from "../components/chat/ChatSidebar";
import { ErrorAlert } from "../components/common/ErrorAlert";
import { useChat } from "../hooks/useChat";
import { NEW_CHAT_EVENT } from "../utils/chatEvents";

export function ChatPage() {
  const [message, setMessage] = useState("");
  const [collapsed, setCollapsed] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const {
    sessions,
    activeSession,
    activeId,
    setActiveId,
    newChat,
    renameChat,
    deleteChat,
    sendMessage,
    loading,
    historyLoading,
    error,
    isAuthenticated,
  } = useChat();

  useEffect(() => {
    if (activeSession?.messages.length) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [activeSession?.id, activeSession?.messages.length, loading]);

  useEffect(() => {
    const resetInput = () => setMessage("");
    window.addEventListener(NEW_CHAT_EVENT, resetInput);
    return () => window.removeEventListener(NEW_CHAT_EVENT, resetInput);
  }, []);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const next = message;
    setMessage("");
    await sendMessage(next);
  }

  return (
    <section id="chat" className="py-16">
      <ChatSidebar
        sessions={sessions}
        activeId={activeId}
        collapsed={collapsed}
        loading={historyLoading}
        onToggle={() => setCollapsed((current) => !current)}
        onNewChat={newChat}
        onSelect={setActiveId}
        onRename={renameChat}
        onDelete={(id) => void deleteChat(id)}
      />
      <div className="grid gap-6 lg:pl-24">
        <div className="glass-panel rounded-3xl p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="mb-2 text-xs uppercase tracking-[0.3em] text-moss-100/70">
                Mentor chat
              </p>
              <h2 className="text-3xl font-semibold text-white">Ask follow-up questions.</h2>
            </div>
            <button
              type="button"
              onClick={newChat}
              className="inline-flex rounded-full border border-white/10 bg-white/10 px-3 py-2 text-xs text-white transition hover:border-moss-300/40 sm:px-4 sm:text-sm"
            >
              New chat
            </button>
          </div>
        </div>

        <div className="glass-panel min-h-[620px] rounded-3xl p-4 md:p-6">
          {error ? <ErrorAlert message={error} /> : null}
          <div className="mb-4 h-[460px] space-y-4 overflow-auto pr-1">
            {historyLoading && !activeSession?.messages.length ? (
              <div className="grid h-full place-items-center text-sm text-white/50">
                Loading saved conversation...
              </div>
            ) : activeSession?.messages.length ? (
              activeSession.messages.map((chatMessage) => (
                <motion.div
                  key={chatMessage.id}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex ${chatMessage.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[min(680px,90%)] rounded-3xl px-5 py-4 text-sm leading-7 ${
                      chatMessage.role === "user"
                        ? "bg-moss-100 text-black"
                        : "border border-white/10 bg-black/35 text-white/75"
                    }`}
                  >
                    {chatMessage.content}
                  </div>
                </motion.div>
              ))
            ) : (
              <div className="grid h-full place-items-center text-center text-white/50">
                <div>
                  <FiChevronLeft className="mx-auto mb-4 text-3xl text-moss-100/70" />
                  <p>
                    {isAuthenticated
                      ? "Start a mentor conversation. Your chats are saved to your account."
                      : "Start a mentor conversation. Sign in to save chats across sessions."}
                  </p>
                </div>
              </div>
            )}
            {loading ? (
              <div className="flex justify-start">
                <div className="rounded-full border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/60">
                  Mentor is typing...
                </div>
              </div>
            ) : null}
            <div ref={bottomRef} />
          </div>
          <form onSubmit={handleSubmit} className="flex gap-3 rounded-full border border-white/10 bg-black/35 p-2">
            <input
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Ask CodeMentor..."
              className="min-w-0 flex-1 bg-transparent px-4 text-white outline-none placeholder:text-white/35"
            />
            <button
              type="submit"
              disabled={loading || !message.trim()}
              className="grid h-12 w-12 place-items-center rounded-full bg-moss-100 text-black transition hover:bg-white disabled:opacity-50"
              aria-label="Send message"
            >
              <FiSend />
            </button>
          </form>
        </div>
      </div>
    </section>
  );
}
