"use client";

import { useState } from "react";
import { useApiData } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { asString } from "@/lib/utils";

export interface StrategyEntry {
  id?: string;
  skill?: string;
  type?: string;
  name_vi?: string;
  rule_vi?: string;
  steps_vi?: string[];
  traps_vi?: string[];
  variants?: Array<{ name_vi?: string; rule_vi?: string; steps_vi?: string[] }>;
  [key: string]: unknown;
}

export function strategyRule(value: unknown): string {
  if (!value || typeof value !== "object") return "";
  return asString((value as { rule_vi?: string }).rule_vi);
}

/** Collapsible, sourced study panel: the rule and the solving steps for each question type. */
export default function StrategyPanel({ skill }: { skill: "reading" | "listening" | "writing" | "speaking" }) {
  const { t } = useI18n();
  const [selected, setSelected] = useState("");
  const state = useApiData<StrategyEntry[]>(`/knowledge/strategies?skill=${encodeURIComponent(skill)}`);
  const items = Array.isArray(state.data) ? state.data : [];
  const active = items.find((item) => item.id === selected) ?? items[0];

  return (
    <details className="card">
      <summary className="cursor-pointer font-semibold">{t("solvingMethods")}</summary>
      <div className="mt-4 space-y-3">
        {state.loading && <p className="muted">{t("loading")}</p>}
        {state.error && <p className="notice" role="alert">{t("errorPrefix")} {state.error}</p>}
        {!state.loading && items.length === 0 && <p className="muted">{t("noData")}</p>}
        {items.length > 0 && (
          <label className="block">
            <span className="label">{t("questionType")}</span>
            <select
              className="input"
              value={active?.id ?? ""}
              onChange={(event) => setSelected(event.target.value)}
            >
              {items.map((item) => (
                <option key={item.id ?? item.type} value={item.id ?? item.type}>
                  {asString(item.name_vi, asString(item.type, "—"))}
                </option>
              ))}
            </select>
          </label>
        )}
        {active && (
          <div className="space-y-2 text-sm">
            <p><strong>{t("rule")}:</strong> {asString(active.rule_vi)}</p>
            {active.steps_vi && active.steps_vi.length > 0 && (
              <div>
                <strong>{t("steps")}:</strong>
                <ol className="ml-5 mt-1 list-decimal space-y-1">
                  {active.steps_vi.map((step, index) => <li key={index}>{asString(step)}</li>)}
                </ol>
              </div>
            )}
            {active.variants && active.variants.length > 0 && (
              <div>
                <strong>{t("variants")}:</strong>
                <ul className="ml-5 mt-1 list-disc space-y-1">
                  {active.variants.map((variant, index) => (
                    <li key={index}>
                      <span className="font-semibold">{asString(variant.name_vi)}</span>: {asString(variant.rule_vi)}
                      {variant.steps_vi && variant.steps_vi.length > 0 && (
                        <span className="muted"> — {variant.steps_vi.map((step) => asString(step)).join(" → ")}</span>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {active.traps_vi && active.traps_vi.length > 0 && (
              <p><strong>{t("traps")}:</strong> {active.traps_vi.map((trap) => asString(trap)).join("; ")}</p>
            )}
          </div>
        )}
        <p className="muted text-xs">{t("methodDisclaimer")}</p>
      </div>
    </details>
  );
}
