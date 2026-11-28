"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import AudioNotice from "@/components/AudioNotice";
import BilingualText from "@/components/BilingualText";
import ExerciseCard from "@/components/ExerciseCard";
import Loading from "@/components/Loading";
import StrategyPanel, { strategyRule } from "@/components/StrategyPanel";
import MasterMethodPanel from "@/components/MasterMethodPanel";
import { useI18n } from "@/lib/i18n";
import type { ExerciseDetail, ExerciseResult, ExerciseSummary } from "@/lib/types";
import { asString, displayValue, optionsList } from "@/lib/utils";

const speeds = [0.75, 1, 1.25, 1.5];

export default function ListeningPage() {
  const { t } = useI18n();
  const [section, setSection] = useState("");
  const [questionType, setQuestionType] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<ExerciseResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [startedAt, setStartedAt] = useState(() => Date.now());
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const params = new URLSearchParams();
  if (section) params.set("section", section);
  if (questionType) params.set("question_type", questionType);
  const query = params.toString();
  const listPath = `/listening/exercises${query ? `?${query}` : ""}`;
  const list = useApiData<ExerciseSummary[] | { items: ExerciseSummary[] }>(listPath);
  const detail = useApiData<ExerciseDetail>(selectedId ? `/listening/exercises/${encodeURIComponent(selectedId)}` : null);
  const items = Array.isArray(list.data) ? list.data : list.data?.items ?? [];

  const exercise = detail.data;
  const hasAudio = exercise?.audio_status === "available" && Boolean(exercise.audio_url);

  useEffect(() => {
    if (audioRef.current) audioRef.current.playbackRate = speed;
  }, [speed, exercise?.id]);

  function select(id: string) {
    setSelectedId(id);
    setAnswers({});
    setResult(null);
    setError(null);
    setStartedAt(Date.now());
  }

  async function submit() {
    if (!exercise) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await apiPost<ExerciseResult>(`/listening/exercises/${encodeURIComponent(exercise.id)}/submit`, {
        mode: "practice",
        answers,
        time_spent_seconds: Math.max(1, Math.round((Date.now() - startedAt) / 1000)),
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
        <h1 className="text-2xl font-black">{t("listening")}</h1>
        <p className="muted">
          <BilingualText vi="Bài tập nghe thật từ máy chủ; transcript là chế độ học khi không có audio." en="Real listening exercises from the server; transcript study mode when audio is missing." />
        </p>
      </header>

      <div className="notice" role="note"><p>{t("noAudioDisclaimer")}</p></div>
      <MasterMethodPanel />
      <StrategyPanel skill="listening" />
      {list.error && <p className="notice" role="alert">{t("errorPrefix")} {list.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}

      <section className="card">
        <h2 className="section-title">{t("filters")}</h2>
        <div className="flex flex-wrap gap-3">
          <label className="flex-1 min-w-40">
            <span className="label">{t("listeningSection")}</span>
            <select className="input" value={section} onChange={(event) => setSection(event.target.value)}>
              <option value="">{t("all")}</option>
              {[1, 2, 3, 4].map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
          </label>
          <label className="flex-1 min-w-40">
            <span className="label">{t("questionType")}</span>
            <input className="input" value={questionType} onChange={(event) => setQuestionType(event.target.value)} placeholder="Multiple Choice…" />
          </label>
        </div>
      </section>

      {list.loading ? <Loading /> : (
        <section>
          <h2 className="section-title">{t("exercises")}</h2>
          {items.length === 0 && <p className="muted">{t("noData")}</p>}
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {items.map((item) => (
              <ExerciseCard key={item.id} exercise={item} href="#exercise-detail">
                <button type="button" className="btn btn-sm self-start" onClick={() => select(item.id)}>{t("detail")}</button>
              </ExerciseCard>
            ))}
          </div>
        </section>
      )}

      {selectedId && (
        <section id="exercise-detail" className="space-y-4" aria-live="polite">
          {detail.loading && <Loading />}
          {detail.error && <p className="notice" role="alert">{t("errorPrefix")} {detail.error}</p>}
          {exercise && (
            <>
              <div className="card space-y-4">
                <h2 className="text-xl font-bold">{exercise.title || exercise.id}</h2>
                <AudioNotice status={exercise.audio_status} transcriptAvailable={exercise.transcript_available} />
                {hasAudio && exercise.audio_url ? (
                  <div className="space-y-2">
                    <audio ref={audioRef} controls src={exercise.audio_url} className="w-full" aria-label={`${t("listening")}: ${exercise.title ?? exercise.id}`} />
                    <fieldset className="flex flex-wrap items-center gap-3">
                      <legend className="text-sm font-semibold">{t("playbackSpeed")}</legend>
                      {speeds.map((value) => (
                        <label key={value} className="flex items-center gap-1 text-sm">
                          <input
                            type="radio"
                            name="playback-speed"
                            checked={speed === value}
                            onChange={() => setSpeed(value)}
                            className="accent-teal-700"
                          />
                          {value}×
                        </label>
                      ))}
                    </fieldset>
                  </div>
                ) : (
                  <p className="muted">{t("noAudioSpeed")}</p>
                )}
                {exercise.transcript && (
                  <details>
                    <summary className="cursor-pointer font-semibold">{t("transcriptStudyMode")} ({t("transcript")})</summary>
                    <p className="muted mt-2 whitespace-pre-wrap">{exercise.transcript}</p>
                  </details>
                )}
              </div>

              <form
                className="card space-y-5"
                onSubmit={(event) => { event.preventDefault(); void submit(); }}
              >
                <h2 className="section-title">{t("questions")}</h2>
                {exercise.questions.map((question, index) => {
                  const options = optionsList(question.options);
                  const value = answers[question.id] ?? "";
                  return (
                    <fieldset key={question.id} className="rounded-lg border border-line p-4">
                      <legend className="px-1 font-semibold">{index + 1}. {question.prompt ?? question.id} <span className="chip">{asString(question.type, "—")}</span></legend>
                      {options.length > 0 ? (
                        <div className="mt-3 space-y-2">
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
            <span className="badge">{t("audioStatus")}: {displayValue(result.audio_status, "—")}</span>
          </div>
          <ul className="space-y-3">
            {(result.per_question ?? []).map((item, index) => (
              <li key={item.question_id ?? item.item_id ?? item.id ?? index} className="rounded-lg border border-line p-4">
                <p className="font-semibold">{index + 1}. {item.question_id ?? item.item_id ?? item.id ?? ""} — {item.correct ? t("correct") : "✗"}</p>
                <p className="muted">{t("explanation")}: {displayValue(item.explanation_vi ?? item.explanation)}</p>
                <p className="muted">{t("keywords")}: {displayValue(item.keywords)}</p>
                <p className="muted">{t("distractors")}: {displayValue(item.distractors)}</p>
                <p className="muted">{t("spellingNotes")}: {displayValue(item.spelling_notes)}</p>
                  {strategyRule(item.strategy) && <p className="muted">{t("solvingMethods")}: {strategyRule(item.strategy)}</p>}
                  {item.location && <p className="muted">{t("evidenceLocation")}: {displayValue(item.location.label_vi)} — {displayValue(item.location.text)}</p>}
              </li>
            ))}
          </ul>
          <p className="muted">{t("errorPatterns")}: {displayValue(result.mistakes)}</p>
        </section>
      )}
    </div>
  );
}
