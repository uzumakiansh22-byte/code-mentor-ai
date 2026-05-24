import Editor from "@monaco-editor/react";
import { motion } from "framer-motion";
import { useEffect, useState } from "react";

const previewCode = `def mentor(code):
    analysis = inspect(code)
    bugs = detect_risks(analysis)
    return improve(code, bugs)`;

export function EditorPreview() {
  const [typed, setTyped] = useState("");

  useEffect(() => {
    let index = 0;
    const interval = window.setInterval(() => {
      index = (index + 1) % (previewCode.length + 1);
      setTyped(previewCode.slice(0, index));
    }, 55);
    return () => window.clearInterval(interval);
  }, []);

  return (
    <motion.div
      initial={{ opacity: 0, rotateX: 8, y: 30 }}
      animate={{ opacity: 1, rotateX: 0, y: 0 }}
      transition={{ duration: 0.8 }}
      className="relative rounded-3xl border border-white/10 bg-white/[0.06] p-3 shadow-glass backdrop-blur-2xl"
    >
      <div className="absolute -inset-10 -z-10 rounded-full bg-moss-300/20 blur-3xl" />
      <div className="overflow-hidden rounded-2xl border border-white/10 bg-black/70">
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-3 text-xs text-white/50">
          <span>analysis.py</span>
          <span className="text-moss-100">AI ready</span>
        </div>
        <Editor
          height="300px"
          language="python"
          value={typed}
          theme="vs-dark"
          options={{
            readOnly: true,
            minimap: { enabled: false },
            fontSize: 14,
            lineNumbers: "on",
            wordWrap: "on",
            scrollBeyondLastLine: false,
            renderLineHighlight: "none",
          }}
        />
      </div>
    </motion.div>
  );
}
