"use client";

import { useI18n } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export default function Loading({ variant = "page", label }: { variant?: "page" | "inline"; label?: string }) {
  const { t } = useI18n();
  const text = label ?? t("loading");
  if (variant === "inline") {
    return (
      <span role="status" className="inline-flex items-center gap-2 text-sm text-muted">
        <span aria-hidden="true" className="h-3 w-3 rounded-full border-2 border-brand border-t-transparent" />
        {text}
      </span>
    );
  }
  return (
    <div role="status" aria-live="polite" className="space-y-4 p-2">
      <span className="sr-only">{text}</span>
      <div className={cn("h-7 w-1/3 rounded bg-line/60")} />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[0, 1, 2, 3].map((item) => (
          <div key={item} className="h-28 rounded-xl border border-line bg-panel/60" />
        ))}
      </div>
      <div className="h-48 rounded-xl border border-line bg-panel/60" />
    </div>
  );
}
