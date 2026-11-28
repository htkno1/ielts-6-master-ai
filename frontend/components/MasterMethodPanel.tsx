"use client";

import { useState } from "react";
import { useApiData } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { asString } from "@/lib/utils";

interface MethodEntry {
  id?: string;
  title_vi?: string;
  rule_vi?: string;
  steps_vi?: string[];
  traps_vi?: string[];
  matrix?: Array<{ type?: string; mode?: string; locate?: string; answer_shape?: string }>;
}

const PIPELINE = [
  { key: "skim", vi: "SKIM 60s", en: "SKIM 60s" },
  { key: "question", vi: "Đọc câu hỏi", en: "Read the question" },
  { key: "scan", vi: "SCAN 20–30s", en: "SCAN 20–30s" },
  { key: "locate", vi: "Định vị P#-C#", en: "Locate P#-C#" },
  { key: "write", vi: "Full câu + check", en: "Full sentence + check" },
];

/** One consolidated, skimmable panel: the whole method from skimming to verified answer. */
export default function MasterMethodPanel() {
  const { t, lang } = useI18n();
  const [selected, setSelected] = useState("");
  const state = useApiData<MethodEntry[]>("/knowledge/master-methods");
  const items = Array.isArray(state.data) ? state.data : [];
  const active = items.find((item) => item.id === selected) ?? items[0];

  return (
    <details className="card" open>
      <summary className="cursor-pointer font-semibold">{t("masterMethods")}</summary>
      <div className="mt-4 space-y-4">
        <div className="flex flex-wrap items-center gap-1 text-xs font-bold">
          {PIPELINE.map((step, index) => (
            <span key={step.key} className="contents">
              <span className="chip border border-brand/30 text-brand">{lang === "vi" ? step.vi : step.en}</span>
              {index < PIPELINE.length - 1 && <span aria-hidden="true" className="text-muted">→</span>}
            </span>
          ))}
        </div>
        {state.loading && <p className="muted">{t("loading")}</p>}
        {state.error && <p className="notice" role="alert">{t("errorPrefix")} {state.error}</p>}
        {!state.loading && items.length === 0 && <p className="muted">{t("noData")}</p>}
        {items.length > 0 && (
          <label className="block">
            <span className="label">{t("method")}</span>
            <select className="input" value={active?.id ?? ""} onChange={(event) => setSelected(event.target.value)}>
              {items.map((item) => (
                <option key={item.id} value={item.id}>{asString(item.title_vi, asString(item.id, "—"))}</option>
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
            {active.matrix && active.matrix.length > 0 && (
              <div className="overflow-x-auto">
                <strong>{t("quickReference")}</strong>
                <table className="mt-1 w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-line">
                      <th className="py-1 pr-2">{t("questionType")}</th>
                      <th className="py-1 pr-2">{t("mode")}</th>
                      <th className="py-1 pr-2">{t("evidence")}</th>
                      <th className="py-1">{t("answerShape")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {active.matrix.map((row, index) => (
                      <tr key={index} className="border-b border-line/60 align-top">
                        <td className="py-1 pr-2 font-medium">{asString(row.type)}</td>
                        <td className="py-1 pr-2">{asString(row.mode)}</td>
                        <td className="py-1 pr-2">{asString(row.locate)}</td>
                        <td className="py-1">{asString(row.answer_shape)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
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
