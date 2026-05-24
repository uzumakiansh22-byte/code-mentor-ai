import { FiAlertTriangle, FiRefreshCw } from "react-icons/fi";

interface ErrorAlertProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorAlert({ message, onRetry }: ErrorAlertProps) {
  return (
    <div className="flex flex-col gap-3 rounded-2xl border border-red-300/20 bg-red-500/10 p-4 text-red-100 backdrop-blur-xl sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-3">
        <FiAlertTriangle className="shrink-0" />
        <p className="text-sm">{message}</p>
      </div>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center justify-center gap-2 rounded-full border border-red-200/20 px-4 py-2 text-sm transition hover:bg-red-200/10"
        >
          <FiRefreshCw />
          Retry
        </button>
      ) : null}
    </div>
  );
}
