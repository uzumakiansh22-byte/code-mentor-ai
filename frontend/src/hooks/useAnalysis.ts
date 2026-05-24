import { useCallback, useState } from "react";
import { codeMentorApi } from "../services/api";
import type { AnalyzeResponse, CodeRequest } from "../types/api";

export function useAnalysis() {
  const [data, setData] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const analyze = useCallback(async (payload: CodeRequest) => {
    setLoading(true);
    setError(null);
    try {
      const response = await codeMentorApi.analyze(payload);
      setData(response);
      return response;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Analysis failed.";
      setError(message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  return { data, loading, error, analyze, setError };
}
