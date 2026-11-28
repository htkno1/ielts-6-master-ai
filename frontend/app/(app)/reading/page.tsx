"use client";

import { useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import ExerciseCard from "@/components/ExerciseCard";
import Loading from "@/components/Loading";
import StrategyPanel, { strategyRule } from "@/components/StrategyPanel";
import MasterMethodPanel from "@/components/MasterMethodPanel";
import { useI18n } from "@/lib/i18n";
import type { ExerciseDetail, ExerciseResult, ExerciseSummary, Question } from "@/lib/types";
import { asString, displayValue, optionsList } from "@/lib/utils";

function optionsFor(question: Question) {
  const options = optionsList(question.options);
  if (options.length > 0) return options;
  const type = asString(question.type).toLowerCase();
  if (type.includes("yes") || type.includes("no")) {
    return ["Yes", "No", "Not Given"].map((value) => ({ value, label: value }));
  }
  if (type.includes("true") || type.includes("false")) {
    return ["True", "False", "Not Given"].map((value) => ({ value, label: value }));
  }
  return [];
}

export default function ReadingPage() {
  const { t } = useI18n();
  const [format, setFormat] = useState("");
  const [questionType, setQuestionType] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<ExerciseResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const query = new URLSearchParams();
  if (format) query.set("format", format);
  if (questionType) query.set("question_type", questionType);
  const queryString = query.toString();
  const list = useApiData<ExerciseSummary[] | { items: ExerciseSummary[] }>(`/reading/exercises${queryString ? `?${queryString}` : ""}`);
  const detail = useApiData<ExerciseDetail>(selectedId ? `/reading/exercises/${encodeURIComponent(selectedId)}` : null);
  const items = Array.isArray(list.data) ? list.data : list.data?.items ?? [];
  const exercise = detail.data;

  function select(id: string) {
    setSelectedId(id);
    setAnswers({});
    setResult(null);
    setError(null);
  }

  async function submit() {
    if (!exercise) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await apiPost<ExerciseResult>(`/reading/exercises/${encodeURIComponent(exercise.id)}/submit`, {
        mode: "practice",
        answers,
        time_spent_seconds: 0,
      }));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Submission failed");
    } finally {
      setBusy(false);
    }
  }

  const questionById = (id: string | undefined) => exercise?.questions.find((question) => question.id === id);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("reading")}</h1>
        <p className="muted">
          <BilingualText vi="Đọc bài, trả lời và xem dẫn chứng cùng phân tích diễn giải." en="Read the passage, answer, then review evidence and paraphrase analysis." />
        </p>
      </header>
      <MasterMethodPanel />
      <StrategyPanel skill="reading" />
      {list.error && <p className="notice" role="alert">{t("errorPrefix")} {list.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}

      <section className="card">
        <h2 className="section-title">{t("filters")}</h2>
        <div className="flex flex-wrap gap-3">
          <label className="min-w-40 flex-1">
            <span className="label">{t("format")}</span>
            <select className="input" value={format} onChange={(event) => setFormat(event.target.value)}>
              <option value="">{t("all")}</option>
              <option value="academic">Academic</option>
              <option value="general">General Training</option>
            </select>
          </label>
          <label className="min-w-40 flex-1">
            <span className="label">{t("questionType")}</span>
            <input className="input" value={questionType} onChange={(event) => setQuestionType(event.target.value)} placeholder="T/F/NG, Matching Headings…" />
          </label>
        </div>
      </section>

      {list.loading ? <Loading /> : (
        <section>
          <h2 className="section-title">{t("exercises")}</h2>
          {items.length === 0 && <p className="muted">{t("noData")}</p>}
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {items.map((item) => (
              <ExerciseCard key={item.id} exercise={item} href="#reading-detail">
                <button type="button" className="btn self-start" onClick={() => select(item.id)}>{t("detail")}</button>
              </ExerciseCard>
            ))}
          </div>
        </section>
      )}

      {selectedId && (
        <section id="reading-detail" className="space-y-4" aria-live="polite">
          {detail.loading && <Loading />}
          {detail.error && <p className="notice" role="alert">{t("errorPrefix")} {detail.error}</p>}
          {exercise && (
            <>
              <article className="card">
                <h2 className="text-xl font-bold">{exercise.title || exercise.id}</h2>
                <div className="mt-2 flex flex-wrap gap-2">
                  <span className="chip">{t("format")}: {displayValue(exercise.format)}</span>
                  <span className="chip">{t("level")}: {displayValue(exercise.level)}</span>
                </div>
                {exercise.instructions_vi && <p className="muted mt-3">{exercise.instructions_vi}</p>}
                <h3 className="section-title mt-5">{t("passage")}</h3>
                <p className="whitespace-pre-wrap leading-relaxed">{exercise.passage ?? t("noData")}</p>
              </article>
              <form className="card space-y-5" onSubmit={(event) => { event.preventDefault(); void submit(); }}>
                <h2 className="section-title">{t("questions")}</h2>
                {exercise.questions.map((question, index) => {
                  const options = optionsFor(question);
                  const value = answers[question.id] ?? "";
                  return (
                    <fieldset key={question.id} className="rounded-lg border border-line p-4">
                      <legend className="px-1 font-semibold">{index + 1}. {question.prompt ?? question.id} <span className="chip">{asString(question.type, "—")}</span></legend>
                      {options.length > 0 ? (
                        <div className="mt-3 grid gap-2 sm:grid-cols-2">
                          {options.map((option) => (
                            <label key={option.value} className="flex items-start gap-2 text-sm">
                              <input type="radio" name={question.id} checked={value === option.value} onChange={() => setAnswers((prev) => ({ ...prev, [question.id]: option.value }))} className="mt-1 accent-teal-700" />
                              <span>{option.label}</span>
                            </label>
                          ))}
                        </div>
                      ) : (
                        <input className="input mt-3" value={value} onChange={(event) => setAnswers((prev) => ({ ...prev, [question.id]: event.target.value }))} aria-label={`${t("answer")} ${index + 1}`} />
                      )}
                    </fieldset>
                  );
                })}
                <button type="submit" className="btn-primary" disabled={busy || exercise.questions.length === 0}>{busy ? t("saving") : t("submit")}</button>
              </form>
            </>
          )}
        </section>
      )}

      {result && (
        <section className="card space-y-4" aria-live="polite">
          <h2 className="section-title">{t("submitted")}</h2>
          <div className="flex flex-wrap gap-3">
            <span className="badge">{t("score")}: {displayValue(result.score, "—")}</span>
            <span className="badge">{t("correct")}: {displayValue(result.correct, "—")} / {displayValue(result.total, "—")}</span>
          </div>
          <ul className="space-y-3">
            {(result.per_question ?? []).map((item, index) => {
              const id = item.question_id ?? item.item_id ?? item.id;
              const source = questionById(id);
              return (
                <li key={id ?? index} className="rounded-lg border border-line p-4">
                  <p className="font-semibold">{index + 1}. {id ?? ""} — {item.correct ? t("correct") : "✗"}</p>
                  <p className="muted">{t("explanation")}: {displayValue(item.explanation_vi ?? item.explanation ?? source?.explanation_vi)}</p>
                  <p className="muted">{t("evidence")}: {displayValue(source?.evidence)}</p>
                  <p className="muted">{t("paraphrase")}: {displayValue(source?.paraphrase)}</p>
                   {strategyRule(item.strategy) && <p className="muted">{t("solvingMethods")}: {strategyRule(item.strategy)}</p>}
                   {item.location && <p className="muted">{t("evidenceLocation")}: {displayValue(item.location.label_vi)} — {displayValue(item.location.text)}</p>}
                </li>
              );
            })}
          </ul>
          <div className="grid gap-4 md:grid-cols-2">
            <div><h3 className="font-bold">{t("evidence")}</h3><p className="muted">{displayValue(result.evidence)}</p></div>
            <div><h3 className="font-bold">{t("vocabulary")}</h3><p className="muted">{displayValue(result.vocabulary ?? exercise?.vocabulary)}</p></div>
          </div>
          <div><h3 className="font-bold">{t("paraphrase")}</h3><p className="muted">{displayValue(result.paraphrase_analysis ?? exercise?.paraphrase_analysis)}</p></div>
        </section>
      )}
    </div>
  );
}
