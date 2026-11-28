"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { ApiError, apiPost, apiPut, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import { useI18n } from "@/lib/i18n";
import type { Exam, ExamAnalysis, ExamSession, Question } from "@/lib/types";
import { asArray, asRecord, asString, displayValue, formatDuration, optionsList } from "@/lib/utils";

export default function ExamsPage() {
  const { t } = useI18n();
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [currentIndex, setCurrentIndex] = useState(0);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [analysis, setAnalysis] = useState<ExamAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const submittedRef = useRef(false);

  const exams = useApiData<Exam[] | { items: Exam[] }>("/exams");
  const history = useApiData<unknown>("/exams/history");
  const session = useApiData<ExamSession | null>(sessionId ? `/exams/sessions/${encodeURIComponent(sessionId)}` : null);
  const examList = Array.isArray(exams.data) ? exams.data : exams.data?.items ?? [];
  const sessionData = session.data;

  const questions = useMemo<Question[]>(() => {
    if (sessionData?.questions && sessionData.questions.length > 0) return sessionData.questions;
    const ids: string[] = [];
    const sections = asArray(asRecord(asRecord(sessionData).exam).sections);
    for (const section of sections) {
      for (const id of asArray(asRecord(section).question_ids)) {
        const value = asString(id);
        if (value) ids.push(value);
      }
    }
    return ids.map((id) => ({ id }));
  }, [sessionData]);

  const examTitle = asString(
    asRecord(asRecord(sessionData).exam).title ?? asRecord(sessionData).exam_title,
    t("exam"),
  );

  useEffect(() => {
    const fromServer = asRecord(sessionData?.answers);
    const restored = Object.fromEntries(Object.entries(fromServer).map(([key, value]) => [key, asString(value)]));
    setAnswers(restored);
  }, [sessionData?.id, sessionData?.answers]);

  useEffect(() => {
    const endsAt = sessionData?.ends_at;
    if (!endsAt) {
      setRemaining(null);
      return;
    }
    const target = new Date(endsAt).getTime();
    if (Number.isNaN(target)) {
      setRemaining(null);
      return;
    }
    const tick = () => setRemaining(Math.max(0, Math.floor((target - Date.now()) / 1000)));
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [sessionData?.ends_at]);

  async function start(examId: string) {
    setBusy(true);
    setError(null);
    setAnalysis(null);
    submittedRef.current = false;
    try {
      const created = await apiPost<ExamSession>(`/exams/${encodeURIComponent(examId)}/start`);
      const id = asString(created.id, asString(created.exam_id, ""));
      if (!id) throw new ApiError("Server did not return a session id");
      setSessionId(id);
      setCurrentIndex(0);
      setAnswers({});
      session.reload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Cannot start exam");
    } finally {
      setBusy(false);
    }
  }

  async function persist(next: Record<string, string>) {
    if (!sessionId) return;
    setSaved(false);
    try {
      await apiPut(`/exams/sessions/${encodeURIComponent(sessionId)}/answers`, { answers: next });
      setSaved(true);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Cannot save answer");
    }
  }

  function answer(questionId: string, value: string) {
    const next = { ...answers, [questionId]: value };
    setAnswers(next);
    void persist(next);
  }

  async function submit() {
    if (!sessionId || submittedRef.current) return;
    submittedRef.current = true;
    setBusy(true);
    setError(null);
    try {
      setAnalysis(await apiPost<ExamAnalysis>(`/exams/sessions/${encodeURIComponent(sessionId)}/submit`));
      history.reload();
    } catch (caught) {
      submittedRef.current = false;
      setError(caught instanceof ApiError ? caught.message : "Cannot submit exam");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (remaining === 0 && sessionId && !submittedRef.current && questions.length > 0) {
      void submit();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [remaining, sessionId, questions.length]);

  const current = questions[Math.min(currentIndex, Math.max(0, questions.length - 1))];
  const currentOptions = current ? optionsList(current.options) : [];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("exams")}</h1>
        <p className="muted">
          <BilingualText vi="Làm đề theo phiên bản máy chủ; đáp án được lưu tự động và thời gian tính từ ends_at." en="Take server-backed exam sessions; answers persist automatically and the timer uses ends_at." />
        </p>
      </header>
      {exams.error && <p className="notice" role="alert">{t("errorPrefix")} {exams.error}</p>}
      {session.error && <p className="notice" role="alert">{t("errorPrefix")} {session.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}

      <section>
        <h2 className="section-title">{t("exams")}</h2>
        {exams.loading ? <Loading /> : (
          <>
            {examList.length === 0 && <p className="muted">{t("noData")}</p>}
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {examList.map((exam) => (
                <article key={exam.id} className="card flex flex-col gap-3">
                  <h3 className="font-bold">{exam.title ?? exam.id}</h3>
                  <div className="flex flex-wrap gap-2 text-xs">
                    <span className="chip">{t("format")}: {displayValue(exam.format)}</span>
                    <span className="chip">{displayValue(exam.duration_minutes, "—")} {t("minutes")}</span>
                  </div>
                  {exam.notes_vi && <p className="muted">{exam.notes_vi}</p>}
                  <button type="button" className="btn-primary self-start" disabled={busy} onClick={() => void start(exam.id)}>
                    {busy ? t("saving") : t("startTime")}
                  </button>
                </article>
              ))}
            </div>
          </>
        )}
      </section>

      {sessionId && (
        <section className="card space-y-5" aria-live="polite">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="section-title mb-0">{examTitle}</h2>
            <div className="flex items-center gap-3">
              <span className="badge tabular-nums">{t("timeLeft")}: {remaining === null ? "—" : formatDuration(remaining)}</span>
              {saved && <span className="badge border-teal-300 text-brand" role="status">{t("answerSaved")}</span>}
            </div>
          </div>
          {session.loading && <Loading variant="inline" />}
          {questions.length === 0 && !session.loading && (
            <p className="notice" role="note">
              <BilingualText vi="Máy chủ chưa trả nội dung câu hỏi cho phiên này." en="The server has not returned question content for this session." />
            </p>
          )}
          <div>
            <h3 className="font-bold">{t("questionNavigation")}</h3>
            <div className="mt-2 flex flex-wrap gap-2">
              {questions.map((question, index) => {
                const answered = Boolean(answers[question.id]);
                return (
                  <button
                    key={question.id}
                    type="button"
                    onClick={() => setCurrentIndex(index)}
                    aria-current={index === currentIndex ? "step" : undefined}
                    className={`h-9 w-9 rounded-lg border text-sm font-bold ${index === currentIndex ? "border-brand bg-brand text-white dark:text-slate-950" : answered ? "border-teal-300 bg-teal-50 text-brand dark:bg-teal-950/40" : "border-line bg-panel"}`}
                  >
                    {index + 1}
                  </button>
                );
              })}
            </div>
          </div>
          {current && (
            <fieldset className="rounded-lg border border-line p-4">
              <legend className="px-1 font-semibold">{currentIndex + 1}. {current.prompt ?? current.question ?? current.id}</legend>
              {currentOptions.length > 0 ? (
                <div className="mt-3 space-y-2">
                  {currentOptions.map((option) => (
                    <label key={option.value} className="flex items-start gap-2 text-sm">
                      <input type="radio" name={`exam-${current.id}`} checked={answers[current.id] === option.value} onChange={() => answer(current.id, option.value)} className="mt-1 accent-teal-700" />
                      <span>{option.label}</span>
                    </label>
                  ))}
                </div>
              ) : (
                <input className="input mt-3" value={answers[current.id] ?? ""} onChange={(event) => answer(current.id, event.target.value)} aria-label={`${t("answer")} ${currentIndex + 1}`} />
              )}
            </fieldset>
          )}
          <div className="flex flex-wrap items-center gap-3">
            <button type="button" className="btn" disabled={currentIndex === 0} onClick={() => setCurrentIndex((value) => Math.max(0, value - 1))}>{t("previous")}</button>
            <button type="button" className="btn" disabled={currentIndex >= questions.length - 1} onClick={() => setCurrentIndex((value) => Math.min(questions.length - 1, value + 1))}>{t("next")}</button>
            <button type="button" className="btn-primary" disabled={busy || !sessionId || submittedRef.current} onClick={() => void submit()}>{busy ? t("saving") : t("submitExam")}</button>
          </div>
        </section>
      )}

      {analysis && (
        <section className="card space-y-3" aria-live="polite">
          <h2 className="section-title">{t("submitted")}</h2>
          <div className="flex flex-wrap gap-3">
            <span className="badge">{t("score")}: {displayValue(analysis.score, "—")}</span>
            <span className="badge">{t("total")}: {displayValue(analysis.total, "—")}</span>
            <span className="badge">{t("estimated")}: {displayValue(analysis.band)}</span>
          </div>
          <p className="muted whitespace-pre-wrap">{displayValue(analysis.analysis)}</p>
          <p className="notice">{t("estimateDisclaimer")}</p>
        </section>
      )}

      <section className="card space-y-3">
        <h2 className="section-title">{t("sessionHistory")}</h2>
        {history.loading && <Loading variant="inline" />}
        {asArray(history.data).length === 0 && !history.loading && <p className="muted">{t("noData")}</p>}
        <ul className="space-y-2">
          {asArray(history.data).map((entry, index) => {
            const record = asRecord(entry);
            return (
              <li key={asString(record.id, String(index))} className="rounded-lg border border-line p-3 text-sm">
                <span className="font-semibold">{asString(record.id, String(index))}</span> · {displayValue(record.started_at ?? record.created_at)} · {displayValue(record.score ?? record.status)}
              </li>
            );
          })}
        </ul>
      </section>
    </div>
  );
}
