import Editor from "@monaco-editor/react";
import { FiCopy } from "react-icons/fi";

interface CodeBlockProps {
  code: string;
  language: string;
  title: string;
}

export function CodeBlock({ code, language, title }: CodeBlockProps) {
  return (
    <div className="overflow-hidden rounded-2xl border border-moss-300/20 bg-black/55">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
        <span className="text-sm font-semibold text-white">{title}</span>
        <button
          type="button"
          onClick={() => navigator.clipboard.writeText(code)}
          className="inline-flex items-center gap-2 rounded-full border border-white/10 px-3 py-1.5 text-xs text-white/70 transition hover:border-moss-300/50 hover:text-moss-100"
        >
          <FiCopy />
          Copy
        </button>
      </div>
      <Editor
        height="360px"
        language={language}
        value={code}
        theme="vs-dark"
        options={{
          readOnly: true,
          minimap: { enabled: false },
          fontSize: 13,
          lineNumbers: "on",
          wordWrap: "on",
          scrollBeyondLastLine: false,
          automaticLayout: true,
          padding: { top: 14, bottom: 14 },
        }}
      />
    </div>
  );
}
