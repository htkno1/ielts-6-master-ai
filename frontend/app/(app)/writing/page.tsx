"use client";

import { useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import ScoreBar from "@/components/ScoreBar";
import StrategyPanel from "@/components/StrategyPanel";
import { useI18n } from "@/lib/i18n";
import type { WritingPrompt, WritingResult } from "@/lib/types";
import { asNumber, asString, bandRange, countWords, displayValue } from "@/lib/utils";

const criteriaKeys = [
  { key: "task_achievement", label: "Task Achievement" },
  { key: "coherence_cohesion", label: "Coherence & Cohesion" },
  { key: "lexical_resource", label: "Lexical Resource" },
  { key: "grammatical_range_accuracy", label: "Grammar Range & Accuracy" },
];

export default function WritingPage() {
  const { t } = useI18n();
  const [taskType, setTaskType] = useState("");
  const [format, setFormat] = useState("");
  const [selectedId, setSelectedId] = useState<string>("");
  const [essay, setEssay] = useState("");
  const [result, setResult] = useState<WritingResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const query = new URLSearchParams();
  if (taskType) query.set("task_type", taskType);
  if (format) query.set("format", format);
  const queryString = query.toString();
  const prompts = useApiData<WritingPrompt[] | { items: WritingPrompt[] }>(`/writing/prompts${queryString ? `?${queryString}` : ""}`);
  const list = Array.isArray(prompts.data) ? prompts.data : prompts.data?.items ?? [];
  const selected = list.find((prompt) => prompt.id === selectedId) ?? null;

  async function submit() {
    if (!selectedId || !essay.trim()) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await apiPost<WritingResult>("/writing/submissions", {
        prompt_id: selectedId,
        task_type: selected?.task_type ?? "task2",
        essay_text: essay,
      }));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Submission failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("writing")}</h1>
        <p className="muted">
          <BilingualText vi="Nộp bài viết và xem phản hồi theo 4 tiêu chí; điểm là ước tính." en="Submit an essay and review four-criterion feedback; bands are estimates." />
        </p>
      </header>
      <div className="notice" role="note"><p>{t("estimateDisclaimer")}</p></div>
      <StrategyPanel skill="writing" />
      {prompts.error && <p className="notice" role="alert">{t("errorPrefix")} {prompts.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}

      {prompts.loading ? <Loading /> : (
        <section className="card space-y-4">
          <h2 className="section-title">{t("prompt")}</h2>
          <div className="flex flex-wrap gap-3">
            <label className="min-w-40 flex-1">
              <span className="label">{t("type", "Loại bài")}</span>
              <select className="input" value={taskType} onChange={(event) => { setTaskType(event.target.value); setSelectedId(""); }}>
                <option value="">{t("all")}</option>
                <option value="task1_academic">Task 1 Academic</option>
                <option value="task1_general">Task 1 General</option>
                <option value="task2">Task 2</option>
              </select>
            </label>
            <label className="min-w-40 flex-1">
              <span className="label">{t("format")}</span>
              <select className="input" value={format} onChange={(event) => { setFormat(event.target.value); setSelectedId(""); }}>
                <option value="">{t("all")}</option>
                <option value="academic">Academic</option>
                <option value="general">General Training</option>
              </select>
            </label>
          </div>
          {list.length === 0 && <p className="muted">{t("noData")}</p>}
          <ul className="grid gap-2 md:grid-cols-2">
            {list.map((prompt) => (
              <li key={prompt.id}>
                <button
                  type="button"
                  onClick={() => { setSelectedId(prompt.id); setResult(null); }}
                  aria-pressed={selectedId === prompt.id}
                  className={`w-full rounded-lg border p-3 text-left text-sm ${selectedId === prompt.id ? "border-brand bg-brand/5" : "border-line hover:bg-surface"}`}
                >
                  <span className="font-semibold">{prompt.title || prompt.id}</span>
                  <span className="muted mt-1 block">{asNumber(prompt.min_words) ?? "—"} {t("words")} · {displayValue(prompt.task_type)}</span>
                </button>
              </li>
            ))}
          </ul>
          {selected && (
            <div className="rounded-lg border border-line bg-surface p-4">
              <p className="whitespace-pre-wrap">{selected.prompt ?? t("noData")}</p>
              {selected.data_description && <p className="muted mt-2 whitespace-pre-wrap">{selected.data_description}</p>}
              {selected.instructions_vi && <p className="muted mt-2">{selected.instructions_vi}</p>}
            </div>
          )}
        </section>
      )}

      <section className="card space-y-3">
        <div className="flex items-center justify-between gap-3">
          <label className="label mb-0" htmlFor="essay-text">{t("answer")}</label>
          <span className="badge" aria-live="polite">{t("wordCount")}: {countWords(essay)}</span>
        </div>
        <textarea
          id="essay-text"
          className="input min-h-72"
          value={essay}
          onChange={(event) => setEssay(event.target.value)}
          placeholder={t("answer")}
          disabled={!selectedId}
        />
        <button type="button" className="btn-primary" onClick={() => void submit()} disabled={busy || !selectedId || !essay.trim()}>
          {busy ? t("saving") : t("submit")}
        </button>
      </section>

      {result && (
        <section className="card space-y-5" aria-live="polite">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="section-title mb-0">{t("criteria")}</h2>
            <span className="badge border-amber-300 text-warn">{t("estimated")}: {bandRange(result.estimated_band_range)}</span>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {criteriaKeys.map(({ key, label }) => {
              const criterion = result.criteria?.[key];
              const range = asNumber(criterion?.estimated_range?.[0]) ?? asNumber(criterion?.band_range?.[0]);
              return (
                <div key={key} className="rounded-lg border border-line p-4">
                  <ScoreBar label={label} value={range} estimated hint={asString(criterion?.rationale, "") || undefined} />
                  <p className="muted mt-1">{t("bandRange")}: {bandRange(criterion?.estimated_range ?? criterion?.band_range)}</p>
                </div>
              );
            })}
          </div>
          <div className="notice"><p>{result.disclaimer ?? t("estimateDisclaimer")}</p></div>
          {result.provider && <p className="muted">{t("provider")}: {displayValue(result.provider)}</p>}
          <div>
            <h3 className="font-bold">{t("strengths")}</h3>
            <p className="muted">{displayValue(result.strengths)}</p>
          </div>
          <div>
            <h3 className="font-bold">{t("issues")}</h3>
            <ul className="prose-compact muted mt-1 text-sm">
              {(result.issues ?? []).map((issue, index) => (
                <li key={index}>
                  <strong>{displayValue(issue.type)}</strong> ({displayValue(issue.severity)}): {displayValue(issue.original)} → {displayValue(issue.suggestion)} — {displayValue(issue.explanation_vi)}
                </li>
              ))}
              {(result.issues ?? []).length === 0 && <li>{t("noData")}</li>}
            </ul>
          </div>
          <div>
            <h3 className="font-bold">{t("correctedSentences")}</h3>
            <ul className="prose-compact muted mt-1 text-sm">
              {(result.corrected_sentences ?? []).map((sentence, index) => (
                <li key={index}>{displayValue(sentence.original)} → {displayValue(sentence.corrected)} ({displayValue(sentence.reason_vi)})</li>
              ))}
              {(result.corrected_sentences ?? []).length === 0 && <li>{t("noData")}</li>}
            </ul>
          </div>
          <div>
            <h3 className="font-bold">{t("paragraphAnalysis")}</h3>
            <p className="muted whitespace-pre-wrap">{displayValue(result.paragraph_analysis)}</p>
          </div>
          <div>
            <h3 className="font-bold">{t("generatedExercise")}</h3>
            <p className="muted whitespace-pre-wrap">{displayValue(result.exercise)}</p>
          </div>
        </section>
      )}
    </div>
  );
}
