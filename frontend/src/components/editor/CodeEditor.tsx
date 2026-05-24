import Editor from "@monaco-editor/react";
import { FiCopy, FiTrash2 } from "react-icons/fi";

interface CodeEditorProps {
  value: string;
  language: string;
  onChange: (value: string) => void;
}

export function CodeEditor({ value, language, onChange }: CodeEditorProps) {
  return (
    <div className="overflow-hidden rounded-2xl border border-white/10 bg-black/45 shadow-glass backdrop-blur-2xl">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
        <div className="flex gap-2">
          <span className="h-3 w-3 rounded-full bg-red-400/80" />
          <span className="h-3 w-3 rounded-full bg-yellow-300/80" />
          <span className="h-3 w-3 rounded-full bg-moss-300/80" />
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => navigator.clipboard.writeText(value)}
            className="rounded-full border border-white/10 p-2 text-white/70 transition hover:border-moss-300/50 hover:text-moss-100"
            aria-label="Copy code"
            title="Copy code"
          >
            <FiCopy />
          </button>
          <button
            type="button"
            onClick={() => onChange("")}
            className="rounded-full border border-white/10 p-2 text-white/70 transition hover:border-red-300/50 hover:text-red-100"
            aria-label="Clear code"
            title="Clear code"
          >
            <FiTrash2 />
          </button>
        </div>
      </div>
      <Editor
        height="420px"
        language={language}
        value={value}
        theme="vs-dark"
        onChange={(next) => onChange(next ?? "")}
        options={{
          minimap: { enabled: false },
          fontSize: 14,
          lineNumbers: "on",
          wordWrap: "on",
          scrollBeyondLastLine: false,
          automaticLayout: true,
          padding: { top: 16, bottom: 16 },
        }}
      />
    </div>
  );
}
