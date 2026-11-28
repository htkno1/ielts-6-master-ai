"use client";

import { useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import { useI18n } from "@/lib/i18n";
import type { Mistake } from "@/lib/types";
import { asString, displayValue, formatDate } from "@/lib/utils";

export default function MistakesPage() {
  const { t } = useI18n();
  const [category, setCategory] = useState("");
  const [resolved, setResolved] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const query = new URLSearchParams();
  if (category) query.set("category", category);
  if (resolved) query.set("resolved", resolved);
  const queryString = query.toString();
  const mistakes = useApiData<Mistake[] | { items: Mistake[] }>(`/mistakes${queryString ? `?${queryString}` : ""}`);
  const list = Array.isArray(mistakes.data) ? mistakes.data : mistakes.data?.items ?? [];
  const categories = Array.from(new Set(list.map((item) => asString(item.category)).filter(Boolean)));

  async function resolve(id: string) {
    setBusyId(id);
    setError(null);
    setMessage(null);
    try {
      await apiPost(`/mistakes/${encodeURIComponent(id)}/resolve`);
      setMessage(`${t("markResolved")}: ${id}`);
      mistakes.reload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Cannot resolve mistake");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("mistakes")}</h1>
        <p className="muted">
          <BilingualText vi="Lỗi sai được ghi nhận từ bài tập; phân loại và đánh dấu đã sửa." en="Mistakes recorded from practice; filter by category and mark as resolved." />
        </p>
      </header>
      {mistakes.error && <p className="notice" role="alert">{t("errorPrefix")} {mistakes.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}
      {message && <p className="notice-info" role="status">{message}</p>}

      <section className="card">
        <h2 className="section-title">{t("filters")}</h2>
        <div className="flex flex-wrap gap-3">
          <label className="min-w-40 flex-1">
            <span className="label">{t("category")}</span>
            <select className="input" value={category} onChange={(event) => setCategory(event.target.value)}>
              <option value="">{t("all")}</option>
              {categories.map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
          </label>
          <label className="min-w-40 flex-1">
            <span className="label">{t("status", "Trạng thái")}</span>
            <select className="input" value={resolved} onChange={(event) => setResolved(event.target.value)}>
              <option value="">{t("all")}</option>
              <option value="true">{t("resolved")}</option>
              <option value="false">{t("unresolved")}</option>
            </select>
          </label>
        </div>
        <p className="muted mt-2">{t("category")}: {displayValue(category, t("all"))} · {t("status", "Trạng thái")}: {displayValue(resolved, t("all"))}</p>
      </section>

      {mistakes.loading ? <Loading /> : (
        <section>
          {list.length === 0 && <p className="muted">{t("noData")}</p>}
          <div className="space-y-3">
            {list.map((mistake) => (
              <article key={mistake.id} className="card space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-bold">{mistake.prompt ?? mistake.id}</h3>
                  <span className={`badge ${mistake.resolved ? "border-teal-300 text-brand" : "border-amber-300 text-warn"}`}>
                    {mistake.resolved ? t("resolved") : t("unresolved")}
                  </span>
                </div>
                <div className="flex flex-wrap gap-2 text-xs">
                  <span className="chip">{t("category")}: {displayValue(mistake.category)}</span>
                  {mistake.skill && <span className="chip">{t("skill")}: {displayValue(mistake.skill)}</span>}
                  <span className="chip">{formatDate(mistake.created_at)}</span>
                </div>
                <p className="muted">{t("answer")}: {displayValue(mistake.given_answer)} → {displayValue(mistake.correct_answer)}</p>
                {mistake.explanation && <p className="muted">{t("explanation")}: {mistake.explanation}</p>}
                {!mistake.resolved && (
                  <button type="button" className="btn" disabled={busyId === mistake.id} onClick={() => void resolve(mistake.id)}>
                    {busyId === mistake.id ? t("saving") : t("markResolved")}
                  </button>
                )}
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
