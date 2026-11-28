"use client";

import { useState } from "react";
import { ApiError, apiGet, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import { useI18n } from "@/lib/i18n";
import type { Recommendation, RoadmapStage } from "@/lib/types";
import { asArray, asRecord, asString, displayValue } from "@/lib/utils";

export default function LearningPage() {
  const { t } = useI18n();
  const roadmap = useApiData<RoadmapStage[] | { stages: RoadmapStage[] }>("/learning/roadmap");
  const next = useApiData<Recommendation | null>("/learning/next");
  const [minutes, setMinutes] = useState(20);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lessonDetail, setLessonDetail] = useState<Record<string, unknown> | null>(null);
  const [busy, setBusy] = useState(false);

  const stages = Array.isArray(roadmap.data) ? roadmap.data : roadmap.data?.stages ?? [];
  const recommendation = next.data;

  async function openLesson(id: string) {
    setError(null);
    setLessonDetail(null);
    try {
      setLessonDetail(await apiGet<Record<string, unknown>>(`/learning/lessons/${encodeURIComponent(id)}`));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Cannot load lesson");
    }
  }

  async function completeLesson(id: string) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await apiPost(`/learning/lessons/${encodeURIComponent(id)}/complete`, { minutes_spent: minutes });
      setMessage(`${t("submitted")} · ${id}`);
      roadmap.reload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Cannot complete lesson");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("learning")}</h1>
        <p className="muted">
          <BilingualText vi="Lộ trình và đề xuất được tạo từ dữ liệu học tập thực tế." en="A roadmap and recommendations built from real learning data." />
        </p>
      </header>
      {(roadmap.error || next.error) && <p className="notice" role="alert">{t("errorPrefix")} {roadmap.error ?? next.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}
      {message && <p className="notice-info" role="status">{message}</p>}

      {roadmap.loading || next.loading ? <Loading /> : (
        <>
          {recommendation && (
            <section className="card space-y-4 border-brand/40">
              <h2 className="section-title">{t("recommendedNext")}</h2>
              <div className="flex flex-wrap gap-2">
                <span className="chip">{t("skill")}: {displayValue(recommendation.skill)}</span>
                <span className="chip">{t("level")}: {displayValue(recommendation.difficulty)}</span>
                {recommendation.lesson_id && <span className="chip">{t("lessons")}: {recommendation.lesson_id}</span>}
                {recommendation.exercise_id && <span className="chip">{t("exercises")}: {recommendation.exercise_id}</span>}
              </div>
              <div>
                <h3 className="font-bold">{t("dailyTargets")}</h3>
                <p className="muted">{displayValue(recommendation.daily_targets)}</p>
              </div>
              <div>
                <h3 className="font-bold">{t("reasons")}</h3>
                <ul className="prose-compact muted mt-1 text-sm">
                  {asArray(recommendation.reasons).map((reason, index) => <li key={index}>{displayValue(reason)}</li>)}
                  {asArray(recommendation.reasons).length === 0 && <li>{t("noData")}</li>}
                </ul>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div><h3 className="font-bold">{t("vocabulary")}</h3><p className="muted">{displayValue(recommendation.vocabulary)}</p></div>
                <div><h3 className="font-bold">{t("grammar")}</h3><p className="muted">{displayValue(recommendation.grammar_revision)}</p></div>
              </div>
              {recommendation.lesson_id && (
                <div className="flex flex-wrap items-center gap-3">
                  <label className="text-sm font-medium" htmlFor="minutes-spent">{t("minutesSpent")}</label>
                  <input id="minutes-spent" className="input w-24" type="number" min={1} value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} />
                  <button type="button" className="btn-primary" disabled={busy} onClick={() => void completeLesson(recommendation.lesson_id!)}>
                    {busy ? t("saving") : t("completeLesson")}
                  </button>
                  <button type="button" className="btn" onClick={() => void openLesson(recommendation.lesson_id!)}>{t("detail")}</button>
                </div>
              )}
            </section>
          )}

          {lessonDetail && (
            <section className="card" aria-live="polite">
              <h2 className="section-title">{asString(lessonDetail.title, asString(lessonDetail.id, t("detail")))}</h2>
              <p className="muted whitespace-pre-wrap">{displayValue(lessonDetail.description ?? lessonDetail.content)}</p>
              {Array.isArray(lessonDetail.objectives) && (
                <ul className="prose-compact mt-3 text-sm">
                  {lessonDetail.objectives.map((objective, index) => <li key={index}>{displayValue(objective)}</li>)}
                </ul>
              )}
            </section>
          )}

          <section>
            <h2 className="section-title">{t("roadmap")}</h2>
            {stages.length === 0 && <p className="muted">{t("noData")}</p>}
            <div className="grid gap-4 lg:grid-cols-2">
              {stages.map((stage, index) => (
                <article key={asString(stage.id, String(index))} className="card space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-lg font-bold">{stage.title || `${t("section")} ${displayValue(stage.stage)}`}</h3>
                    {stage.estimated_hours !== undefined && <span className="chip">{stage.estimated_hours} {t("hours")}</span>}
                  </div>
                  <div>
                    <h4 className="text-sm font-bold">{t("objectives")}</h4>
                    <ul className="prose-compact muted mt-1 text-sm">
                      {asArray(stage.objectives).map((item, i) => <li key={i}>{displayValue(item)}</li>)}
                    </ul>
                  </div>
                  <div>
                    <h4 className="text-sm font-bold">{t("lessons")}</h4>
                    <ul className="mt-1 flex flex-wrap gap-2">
                      {asArray(stage.lessons).map((lesson, i) => {
                        const record = asRecord(lesson);
                        const id = asString(record.id, "");
                        return id ? (
                          <li key={id || i}>
                            <button type="button" className="chip hover:text-brand" onClick={() => void openLesson(id)}>
                              {asString(record.title, id)}
                            </button>
                          </li>
                        ) : null;
                      })}
                    </ul>
                  </div>
                  <div>
                    <h4 className="text-sm font-bold">{t("exercises")}</h4>
                    <p className="muted">{asArray(stage.exercises).map((exercise) => asString(asRecord(exercise).title, asString(asRecord(exercise).id))).join(", ") || "—"}</p>
                  </div>
                  <div className="grid gap-2 sm:grid-cols-2">
                    <div><h4 className="text-sm font-bold">{t("assessmentCriteria", "Tiêu chí đánh giá")}</h4><p className="muted">{displayValue(stage.assessment_criteria)}</p></div>
                    <div><h4 className="text-sm font-bold">{t("completionRequirements", "Yêu cầu hoàn thành")}</h4><p className="muted">{displayValue(stage.completion_requirements)}</p></div>
                  </div>
                </article>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
