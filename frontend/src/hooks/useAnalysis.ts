import { useCallback, useRef, useState } from "react";
import { codeMentorApi } from "../services/api";
import type { AnalyzeResponse, CodeRequest } from "../types/api";

export function useAnalysis() {
  const [data, setData] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestGeneration = useRef(0);

  const analyze = useCallback(async (payload: CodeRequest) => {
    const generation = requestGeneration.current;
    setLoading(true);
    setError(null);
    try {
      const response = await codeMentorApi.analyze(payload);
      if (requestGeneration.current === generation) {
        setData(response);
        return response;
      }
      return null;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Analysis failed.";
      if (requestGeneration.current === generation) {
        setError(message);
        throw err;
      }
      return null;
    } finally {
      if (requestGeneration.current === generation) {
        setLoading(false);
      }
    }
  }, []);

  const reset = useCallback(() => {
    requestGeneration.current += 1;
    setData(null);
    setLoading(false);
    setError(null);
  }, []);

  return { data, loading, error, analyze, reset, setError };
}
