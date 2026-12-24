import { useEffect, useMemo, useState } from "react";
import { FiCheck, FiEdit2, FiMenu, FiMessageCircle, FiPlus, FiSearch, FiTrash2, FiX } from "react-icons/fi";
import type { ChatSession } from "../../hooks/useChat";
import { NEW_CHAT_EVENT } from "../../utils/chatEvents";

interface ChatSidebarProps {
  sessions: ChatSession[];
  activeId?: string;
  collapsed: boolean;
  loading?: boolean;
  onToggle: () => void;
  onNewChat: () => void;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onRename: (id: string, title: string) => Promise<void>;
}

export function ChatSidebar({
  sessions,
  activeId,
  collapsed,
  loading = false,
  onToggle,
  onNewChat,
  onSelect,
  onDelete,
  onRename,
}: ChatSidebarProps) {
  const [query, setQuery] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [savingId, setSavingId] = useState<string | null>(null);
  const [renameError, setRenameError] = useState<string | null>(null);
  const filtered = useMemo(
    () =>
      sessions.filter((session) =>
        session.title.toLowerCase().includes(query.trim().toLowerCase()),
      ),
    [query, sessions],
  );

  useEffect(() => {
    const resetSidebar = () => {
      setQuery("");
      setEditingId(null);
      setDraftTitle("");
      setRenameError(null);
    };
    window.addEventListener(NEW_CHAT_EVENT, resetSidebar);
    return () => window.removeEventListener(NEW_CHAT_EVENT, resetSidebar);
  }, []);

  function beginRename(session: ChatSession) {
    setRenameError(null);
    setEditingId(session.id);
    setDraftTitle(session.title);
  }

  function cancelRename() {
    setEditingId(null);
    setDraftTitle("");
  }

  async function saveRename(id: string) {
    const title = draftTitle.trim();
    if (!title) {
      setRenameError("Conversation title cannot be empty.");
      return;
    }
    setSavingId(id);
    setRenameError(null);
    try {
      await onRename(id, title);
      cancelRename();
    } catch (err) {
      setRenameError(err instanceof Error ? err.message : "Could not rename conversation.");
    } finally {
      setSavingId(null);
    }
  }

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
            {renameError ? <p className="px-2 text-xs text-red-300">{renameError}</p> : null}
            {loading && !sessions.length ? (
              <p className="px-2 text-xs text-white/45">Loading conversations...</p>
            ) : filtered.length ? (
              filtered.map((session) => (
                <div
                  key={session.id}
                  className={`group flex items-center gap-2 rounded-2xl border px-3 py-3 text-sm transition ${
                    activeId === session.id
                      ? "border-moss-300/40 bg-moss-300/15 text-white"
                      : "border-white/5 bg-white/[0.04] text-white/60 hover:text-white"
                  }`}
                >
                  {editingId === session.id ? (
                    <div className="flex min-w-0 flex-1 items-center gap-1">
                      <input
                        value={draftTitle}
                        onChange={(event) => setDraftTitle(event.target.value)}
                        onKeyDown={(event) => {
                          if (event.key === "Enter") void saveRename(session.id);
                          if (event.key === "Escape") cancelRename();
                        }}
                        aria-label="Conversation title"
                        className="min-w-0 flex-1 rounded-lg border border-moss-300/40 bg-black/30 px-2 py-1 text-sm text-white outline-none"
                        maxLength={200}
                      />
                      <button type="button" onClick={() => void saveRename(session.id)} disabled={savingId === session.id} aria-label="Save conversation title" title="Save title" className="rounded-full p-1 text-moss-100 hover:bg-white/10 disabled:opacity-50"><FiCheck /></button>
                      <button type="button" onClick={cancelRename} disabled={savingId === session.id} aria-label="Cancel rename" title="Cancel" className="rounded-full p-1 text-white/50 hover:bg-white/10"><FiX /></button>
                    </div>
                  ) : (
                    <>
                      <button type="button" onClick={() => onSelect(session.id)} className="min-w-0 flex-1 text-left">
                        <span className="line-clamp-2">{session.title}</span>
                      </button>
                      <button type="button" onClick={() => beginRename(session)} aria-label={`Rename ${session.title}`} title="Rename chat" className="shrink-0 rounded-full p-1 text-white/35 opacity-0 transition hover:bg-white/10 hover:text-moss-100 group-hover:opacity-100"><FiEdit2 className="text-xs" /></button>
                      <button type="button" onClick={() => onDelete(session.id)} aria-label={`Delete ${session.title}`} title="Delete chat" className="shrink-0 rounded-full p-1 text-white/35 opacity-0 transition hover:bg-white/10 hover:text-red-300 group-hover:opacity-100"><FiTrash2 className="text-xs" /></button>
                    </>
                  )}
                </div>
              ))
            ) : (
              <p className="px-2 text-xs text-white/40">No matching chats.</p>
            )}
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
