import { codeMentorApi } from "./api";
import type { CodeRequest } from "../types/api";

export const analysisService = {
  analyze(payload: CodeRequest) {
    return codeMentorApi.analyze(payload);
  },

  optimize(payload: CodeRequest) {
    return codeMentorApi.optimize(payload);
  },

  bugs(payload: CodeRequest) {
    return codeMentorApi.bugs(payload);
  },
};
