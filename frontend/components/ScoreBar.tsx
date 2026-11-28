"use client";

import { useI18n } from "@/lib/i18n";
import { cn } from "@/lib/utils";

export default function ScoreBar({
  label,
  value,
  max = 9,
  estimated = false,
  hint,
}: {
  label: string;
  value: number | null;
  max?: number;
  estimated?: boolean;
  hint?: string;
}) {
  const { t } = useI18n();
  const clamped = Math.min(max, Math.max(0, value ?? 0));
  const width = `${Math.round((clamped / max) * 100)}%`;
  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-3 text-sm">
        <span className="font-semibold capitalize">{label}</span>
        <span className="tabular-nums text-muted">
          {value === null ? "—" : value.toFixed(1)} / {max}
          {estimated && <span className="ml-1 text-warn">· {t("estimated")}</span>}
        </span>
      </div>
      <div
        className="h-2.5 overflow-hidden rounded-full bg-line/70"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={value ?? undefined}
      >
        <div className={cn("h-full rounded-full", estimated ? "bg-warn" : "bg-brand")} style={{ width }} />
      </div>
      {hint && <p className="text-xs text-muted">{hint}</p>}
    </div>
  );
}
