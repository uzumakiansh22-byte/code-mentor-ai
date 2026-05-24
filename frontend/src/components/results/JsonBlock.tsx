interface JsonBlockProps {
  value: unknown;
}

export function JsonBlock({ value }: JsonBlockProps) {
  if (value === null || value === undefined || value === "") {
    return <p className="text-sm text-white/45">No data returned by the backend.</p>;
  }

  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return <p className="whitespace-pre-wrap text-sm leading-6 text-white/75">{String(value)}</p>;
  }

  return (
    <pre className="max-h-[420px] overflow-auto rounded-2xl border border-white/10 bg-black/45 p-4 text-xs leading-5 text-moss-50/85">
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}
