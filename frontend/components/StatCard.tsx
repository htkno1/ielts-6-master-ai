"use client";

import type { ReactNode } from "react";
import { useI18n } from "@/lib/i18n";

export default function StatCard({
  label,
  value,
  hint,
  kind = "neutral",
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  kind?: "neutral" | "estimated" | "verified";
}) {
  const { t } = useI18n();
  return (
    <section className="card" aria-label={label}>
      <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</h3>
      <div className="mt-2 flex flex-wrap items-baseline gap-2">
        <span className="text-2xl font-bold tabular-nums text-ink">{value ?? "—"}</span>
        {kind === "estimated" && <span className="badge border-amber-300 text-warn">{t("estimated")}</span>}
        {kind === "verified" && <span className="badge border-teal-300 text-brand">{t("verified")}</span>}
      </div>
      {hint && <p className="muted mt-2">{hint}</p>}
    </section>
  );
}
