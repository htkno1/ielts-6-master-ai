"use client";

import { useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import { useI18n } from "@/lib/i18n";
import type { ReviewResult, VocabularyItem } from "@/lib/types";
import { asArray, asRecord, asString, displayValue } from "@/lib/utils";

function unwrapVocabulary(data: VocabularyItem[] | { items?: VocabularyItem[] } | null): VocabularyItem[] {
  if (Array.isArray(data)) return data;
  return data?.items ?? [];
}

export default function VocabularyPage() {
  const { t } = useI18n();
  const [topic, setTopic] = useState("");
  const [level, setLevel] = useState("");
  const [ratings, setRatings] = useState<Record<string, number>>({});
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const topics = useApiData<unknown>("/vocabulary/topics");
  const query = new URLSearchParams({ limit: "100" });
  if (topic) query.set("topic", topic);
  if (level) query.set("level", level);
  const words = useApiData<VocabularyItem[] | { items?: VocabularyItem[] }>(`/vocabulary?${query.toString()}`);
  const due = useApiData<unknown>("/vocabulary/review/due");
  const topicOptions = asArray(topics.data)
    .map((item, index) => {
      const record = asRecord(item);
      const value = asString(
        record.topic ?? record.slug ?? record.name ?? record.title ?? (typeof item === "string" ? item : record.id),
        "",
      );
      return { value, label: asString(record.name ?? record.title ?? record.topic, value || String(index)) };
    })
    .filter((option) => option.value);

  async function review(word: VocabularyItem) {
    setBusyId(word.id);
    setError(null);
    setMessage(null);
    try {
      const result = await apiPost<ReviewResult>(`/vocabulary/${encodeURIComponent(word.id)}/review`, {
        rating: ratings[word.id] ?? 3,
      });
      setMessage(`${word.word ?? word.id}: ${t("reviewSaved")} ${displayValue(result.interval_days)} ${t("days")}`);
      due.reload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Review failed");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("vocabulary")}</h1>
        <p className="muted">
          <BilingualText vi="Từ vựng IELTS theo chủ đề, kèm phiên âm, nghĩa tiếng Việt và cách dùng." en="IELTS vocabulary by topic with IPA, Vietnamese meanings and collocations." />
        </p>
      </header>
      {(words.error || topics.error || due.error) && <p className="notice" role="alert">{t("errorPrefix")} {words.error ?? topics.error ?? due.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}
      {message && <p className="notice-info" role="status">{message}</p>}

      <section className="card">
        <h2 className="section-title">{t("filters")}</h2>
        <div className="flex flex-wrap gap-3">
          <label className="min-w-40 flex-1">
            <span className="label">{t("topic")}</span>
            <select className="input" value={topic} onChange={(event) => setTopic(event.target.value)}>
              <option value="">{t("all")}</option>
              {topicOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
            </select>
          </label>
          <label className="min-w-40 flex-1">
            <span className="label">{t("level")}</span>
            <select className="input" value={level} onChange={(event) => setLevel(event.target.value)}>
              <option value="">{t("all")}</option>
              <option value="A2">A2</option>
              <option value="B1">B1</option>
              <option value="B2">B2</option>
              <option value="C1">C1</option>
            </select>
          </label>
        </div>
      </section>

      <section className="card">
        <h2 className="section-title">{t("dueReviews")}</h2>
        {due.loading && <Loading variant="inline" />}
        {asArray(due.data).length === 0 && !due.loading && <p className="muted">{t("noData")}</p>}
        <ul className="flex flex-wrap gap-2">
          {asArray(due.data).map((entry, index) => {
            const record = asRecord(entry);
            return (
              <li key={asString(record.id, String(index))} className="chip">
                {asString(record.word ?? record.word_id ?? record.id, String(index))} · {displayValue(record.due_at)}
              </li>
            );
          })}
        </ul>
      </section>

      <section>
        <h2 className="section-title">{t("vocabulary")}</h2>
        {words.loading ? <Loading /> : (
          <>
            {unwrapVocabulary(words.data).length === 0 && <p className="muted">{t("noData")}</p>}
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {unwrapVocabulary(words.data).map((word) => (
                <article key={word.id} className="card flex flex-col gap-2">
                  <div className="flex items-baseline justify-between gap-2">
                    <h3 className="text-lg font-bold">{word.word ?? word.id}</h3>
                    <span className="badge">{displayValue(word.difficulty_level, "—")}</span>
                  </div>
                  <p className="text-sm text-muted">/{displayValue(word.ipa, "—")}/ · {displayValue(word.part_of_speech)}</p>
                  <p><span className="font-semibold">{t("meaningVi")}:</span> {displayValue(word.vietnamese_meaning)}</p>
                  <p className="muted">{displayValue(word.english_definition)}</p>
                  {word.example_sentence && <p className="muted italic">“{word.example_sentence}”</p>}
                  <p className="muted">{t("collocations")}: {displayValue(word.collocations)}</p>
                  <p className="muted">{t("topic")}: {displayValue(word.ielts_topic)}</p>
                  {word.common_mistakes && <p className="muted">{t("errorPatterns")}: {displayValue(word.common_mistakes)}</p>}
                  <div className="mt-auto flex flex-wrap items-center gap-2 pt-3">
                    <label className="sr-only" htmlFor={`rating-${word.id}`}>{t("rating")}: {word.word ?? word.id}</label>
                    <select id={`rating-${word.id}`} className="input w-20" value={ratings[word.id] ?? 3} onChange={(event) => setRatings((prev) => ({ ...prev, [word.id]: Number(event.target.value) }))}>
                      {[0, 1, 2, 3, 4, 5].map((rating) => <option key={rating} value={rating}>{rating}</option>)}
                    </select>
                    <button type="button" className="btn-primary" disabled={busyId === word.id} onClick={() => void review(word)}>
                      {busyId === word.id ? t("saving") : t("review")}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
