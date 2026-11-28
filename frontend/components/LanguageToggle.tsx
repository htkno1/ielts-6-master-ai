"use client";

import { useI18n, type Language } from "@/lib/i18n";
import { cn } from "@/lib/utils";

const options: Array<{ value: Language; label: string }> = [
  { value: "vi", label: "VI" },
  { value: "en", label: "EN" },
];

export default function LanguageToggle() {
  const { lang, setLang, t } = useI18n();
  return (
    <div className="inline-flex rounded-lg border border-line bg-panel p-0.5" role="group" aria-label={t("language", "Ngôn ngữ")}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          onClick={() => setLang(option.value)}
          aria-pressed={lang === option.value}
          className={cn(
            "rounded-md px-2 py-1 text-xs font-bold uppercase transition-colors",
            lang === option.value
              ? "bg-brand text-white dark:text-slate-950"
              : "text-muted hover:text-ink",
          )}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
