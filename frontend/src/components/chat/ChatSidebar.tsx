import { useMemo, useState } from "react";
import { FiMenu, FiMessageCircle, FiPlus, FiSearch } from "react-icons/fi";
import type { ChatSession } from "../../hooks/useChat";

interface ChatSidebarProps {
  sessions: ChatSession[];
  activeId?: string;
  collapsed: boolean;
  onToggle: () => void;
  onNewChat: () => void;
  onSelect: (id: string) => void;
}

export function ChatSidebar({
  sessions,
  activeId,
  collapsed,
  onToggle,
  onNewChat,
  onSelect,
}: ChatSidebarProps) {
  const [query, setQuery] = useState("");
  const filtered = useMemo(
    () =>
      sessions.filter((session) =>
        session.title.toLowerCase().includes(query.trim().toLowerCase()),
      ),
    [query, sessions],
  );

  return (
    <aside
      className={`fixed left-4 top-24 z-30 hidden h-[calc(100vh-7rem)] flex-col rounded-3xl border border-white/10 bg-black/35 p-3 shadow-glass backdrop-blur-2xl transition-all lg:flex ${
        collapsed ? "w-20" : "w-72"
      }`}
    >
      <div className="mb-3 flex items-center justify-between">
        {!collapsed ? <span className="text-sm font-semibold text-white">Mentor Chat</span> : null}
        <button
          type="button"
          onClick={onToggle}
          className="rounded-full border border-white/10 p-2 text-white/70 transition hover:text-moss-100"
          aria-label="Toggle chat sidebar"
          title="Toggle sidebar"
        >
          <FiMenu />
        </button>
      </div>
      {!collapsed ? (
        <>
          <button
            type="button"
            onClick={onNewChat}
            className="mb-3 inline-flex items-center justify-center gap-2 rounded-full bg-moss-100 px-4 py-2 text-sm font-semibold text-black transition hover:bg-white"
          >
            <FiPlus />
            New chat
          </button>
          <label className="mb-4 flex items-center gap-2 rounded-full border border-white/10 bg-white/10 px-3 py-2 text-white/50">
            <FiSearch />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search chats"
              className="min-w-0 flex-1 bg-transparent text-sm text-white outline-none placeholder:text-white/35"
            />
          </label>
          <div className="space-y-2 overflow-auto">
            {filtered.map((session) => (
              <button
                key={session.id}
                type="button"
                onClick={() => onSelect(session.id)}
                className={`w-full rounded-2xl border px-3 py-3 text-left text-sm transition ${
                  activeId === session.id
                    ? "border-moss-300/40 bg-moss-300/15 text-white"
                    : "border-white/5 bg-white/[0.04] text-white/60 hover:text-white"
                }`}
              >
                <span className="line-clamp-2">{session.title}</span>
              </button>
            ))}
          </div>
        </>
      ) : (
        <button
          type="button"
          onClick={onNewChat}
          className="grid h-11 w-11 place-items-center rounded-full bg-moss-100 text-black"
          aria-label="New chat"
          title="New chat"
        >
          <FiMessageCircle />
        </button>
      )}
    </aside>
  );
}
