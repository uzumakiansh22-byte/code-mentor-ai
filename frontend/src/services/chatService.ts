import { codeMentorApi } from "./api";
import type { ChatRequest } from "../types/api";

export const chatService = {
  mentorChat(payload: ChatRequest) {
    return codeMentorApi.mentorChat(payload);
  },
};
