"use client";

import { useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import { useI18n } from "@/lib/i18n";
import type { GrammarResult, GrammarTopic } from "@/lib/types";
import { displayValue, optionsList } from "@/lib/utils";

export default function GrammarPage() {
  const { t } = useI18n();
  const [selectedId, setSelectedId] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<GrammarResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const topics = useApiData<GrammarTopic[] | { items: GrammarTopic[] }>("/grammar/topics");
  const detail = useApiData<GrammarTopic>(selectedId ? `/grammar/topics/${encodeURIComponent(selectedId)}` : null);
  const list = Array.isArray(topics.data) ? topics.data : topics.data?.items ?? [];
  const topic = detail.data;

  function select(id: string) {
    setSelectedId(id);
    setAnswers({});
    setResult(null);
    setError(null);
  }

  async function submit() {
    if (!topic) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await apiPost<GrammarResult>(`/grammar/topics/${encodeURIComponent(topic.id)}/submit`, { answers }));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Submission failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("grammar")}</h1>
        <p className="muted">
          <BilingualText vi="Chủ đề ngữ pháp, giải thích song ngữ và bài tập có đáp án giải thích." en="Grammar topics, bilingual explanations and exercises with explained answers." />
        </p>
      </header>
      {topics.error && <p className="notice" role="alert">{t("errorPrefix")} {topics.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}

      {topics.loading ? <Loading /> : (
        <section>
          <h2 className="section-title">{t("grammarTopic")}</h2>
          {list.length === 0 && <p className="muted">{t("noData")}</p>}
          <div className="flex flex-wrap gap-2">
            {list.map((item) => (
              <button
                key={item.id}
                type="button"
                aria-pressed={selectedId === item.id}
                onClick={() => select(item.id)}
                className={`rounded-lg border px-3 py-2 text-sm font-semibold ${selectedId === item.id ? "border-brand bg-brand/10 text-brand" : "border-line bg-panel hover:bg-surface"}`}
              >
                {item.title ?? item.topic ?? item.id}
              </button>
            ))}
          </div>
        </section>
      )}

      {selectedId && (
        <section className="space-y-4" aria-live="polite">
          {detail.loading && <Loading />}
          {detail.error && <p className="notice" role="alert">{t("errorPrefix")} {detail.error}</p>}
          {topic && (
            <>
              <article className="card space-y-3">
                <h2 className="text-xl font-bold">{topic.title ?? topic.topic ?? topic.id}</h2>
                <p>{topic.explanation_en}</p>
                {topic.explanation_vi && <p className="muted">{topic.explanation_vi}</p>}
                {topic.examples && <ul className="prose-compact muted text-sm">{topic.examples.map((example, index) => <li key={index}>{example}</li>)}</ul>}
              </article>
              <form className="card space-y-4" onSubmit={(event) => { event.preventDefault(); void submit(); }}>
                <h3 className="section-title">{t("exercises")}</h3>
                {(topic.exercises ?? []).map((exercise, index) => {
                  const options = optionsList(exercise.options);
                  const value = answers[exercise.id] ?? "";
                  return (
                    <fieldset key={exercise.id} className="rounded-lg border border-line p-4">
                      <legend className="px-1 font-semibold">{index + 1}. {exercise.prompt ?? exercise.id}</legend>
                      {options.length > 0 ? (
                        <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2">
                          {options.map((option) => (
                            <label key={option.value} className="flex items-center gap-2 text-sm">
                              <input type="radio" name={exercise.id} checked={value === option.value} onChange={() => setAnswers((prev) => ({ ...prev, [exercise.id]: option.value }))} className="accent-teal-700" />
                              {option.label}
                            </label>
                          ))}
                        </div>
                      ) : (
                        <input className="input mt-3" value={value} onChange={(event) => setAnswers((prev) => ({ ...prev, [exercise.id]: event.target.value }))} aria-label={`${t("answer")} ${index + 1}`} />
                      )}
                    </fieldset>
                  );
                })}
                <button type="submit" className="btn-primary" disabled={busy || (topic.exercises ?? []).length === 0}>{busy ? t("saving") : t("submit")}</button>
              </form>
            </>
          )}
        </section>
      )}

      {result && (
        <section className="card space-y-3" aria-live="polite">
          <h2 className="section-title">{t("submitted")}</h2>
          <p className="badge">{t("score")}: {displayValue(result.score, "—")} / {displayValue(result.total, "—")}</p>
          <ul className="prose-compact muted text-sm">
            {(result.explanations ?? []).map((explanation, index) => <li key={index}>{displayValue(explanation)}</li>)}
            {(result.explanations ?? []).length === 0 && <li>{displayValue(result.explanations)}</li>}
          </ul>
        </section>
      )}
    </div>
  );
}
