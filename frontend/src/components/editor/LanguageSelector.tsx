const languages = ["python", "javascript", "typescript", "java", "cpp", "go", "rust"];

interface LanguageSelectorProps {
  value: string;
  onChange: (value: string) => void;
}

export function LanguageSelector({ value, onChange }: LanguageSelectorProps) {
  return (
    <label className="flex items-center gap-3 text-sm text-white/70">
      Language
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="rounded-full border border-white/10 bg-white/10 px-4 py-2 text-white outline-none backdrop-blur-xl transition hover:border-moss-300/40"
      >
        {languages.map((language) => (
          <option key={language} value={language} className="bg-charcoal text-white">
            {language}
          </option>
        ))}
      </select>
    </label>
  );
}
