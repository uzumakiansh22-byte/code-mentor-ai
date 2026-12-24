export const NEW_CHAT_EVENT = "codementor:new-chat";

export function dispatchNewChatEvent() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(NEW_CHAT_EVENT));
  }
}
