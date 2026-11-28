"use client";

import { useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import ScoreBar from "@/components/ScoreBar";
import Sparkline from "@/components/Sparkline";
import StatCard from "@/components/StatCard";
import { useI18n } from "@/lib/i18n";
import type { DashboardData, WeeklyData } from "@/lib/types";
import { asArray, asNumber, asRecord, asString, formatDate, weekSeries, type ChartPoint } from "@/lib/utils";

export default function ProgressPage() {
  const { t } = useI18n();
  const dashboard = useApiData<DashboardData>("/dashboard");
  const weekly = useApiData<WeeklyData>("/dashboard/weekly");
  const exams = useApiData<unknown>("/exams/history");
  const writing = useApiData<unknown>("/writing/submissions");

  const loading = dashboard.loading || weekly.loading || exams.loading || writing.loading;
  const error = dashboard.error ?? weekly.error ?? exams.error ?? writing.error;
  const hours = weekSeries(weekly.data);
  const maxHours = Math.max(1, ...hours.map((point) => point.value));

  const examPoints: ChartPoint[] = asArray(exams.data)
    .map((entry, index) => {
      const record = asRecord(entry);
      const value = asNumber(record.score ?? record.band);
      return value === null ? null : { label: asString(record.created_at ?? record.started_at, `#${index + 1}`), value };
    })
    .filter((point): point is ChartPoint => point !== null);

  const submissionCount = asArray(writing.data).length;
  const target = asNumber(dashboard.data?.target_band);
  const estimate = asNumber(dashboard.data?.estimated_band);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("progress")}</h1>
        <p className="muted">
          <BilingualText vi="Lịch sử luyện tập, giờ học và điểm ước tính — luôn tách biệt với điểm xác minh." en="Practice history, study hours and estimates — always separate from verified scores." />
        </p>
      </header>
      <div className="notice"><p>{t("estimateDisclaimer")}</p></div>
      {error && <p className="notice" role="alert">{t("errorPrefix")} {error}</p>}

      {loading ? <Loading /> : (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label={t("streak")} value={asNumber(dashboard.data?.streak_days) ?? "—"} />
            <StatCard label={t("weeklyHours")} value={asNumber(weekly.data?.learning_hours ?? weekly.data?.total_hours) ?? "—"} hint={t("hours")} />
            <StatCard label={t("estimated")} value={estimate === null ? "—" : estimate.toFixed(1)} kind="estimated" />
            <StatCard label={t("verified")} value={asNumber(dashboard.data?.verified_band) ?? "—"} kind="verified" />
          </section>

          <section className="card space-y-4">
            <h2 className="section-title">{t("weeklyHours")}</h2>
            <div className="space-y-2">
              {hours.length === 0 && <p className="muted">{t("noData")}</p>}
              {hours.map((point, index) => (
                <div key={`${point.label}-${index}`} className="grid grid-cols-[7rem_1fr_4rem] items-center gap-3 text-sm">
                  <span className="truncate text-muted" title={point.label}>{point.label}</span>
                  <div className="h-3 overflow-hidden rounded-full bg-line/60" role="img" aria-label={`${point.label}: ${point.value}`}>
                    <div className="h-full rounded-full bg-brand" style={{ width: `${Math.max(0, Math.min(100, (point.value / maxHours) * 100))}%` }} />
                  </div>
                  <span className="text-right tabular-nums">{point.value.toFixed(1)}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="card space-y-4">
            <h2 className="section-title">{t("history")} ({t("exams")})</h2>
            <Sparkline points={examPoints} ariaLabel={`${t("history")}: ${examPoints.map((point) => `${point.label} ${point.value}`).join(", ")}`} />
            {examPoints.length === 0 && <p className="muted">{t("noData")}</p>}
          </section>

          <section className="card space-y-4">
            <h2 className="section-title">{t("targetProgress")}</h2>
            <ScoreBar label={t("estimated")} value={estimate} estimated hint={target !== null ? `${t("targetBand")}: ${target.toFixed(1)}` : undefined} />
            <p className="muted">{t("writing")}: {submissionCount} · {t("vocabulary")}: {asNumber(dashboard.data?.vocabulary_count) ?? "—"} · {t("grammar")}: {asNumber(dashboard.data?.grammar_mastered) ?? "—"}</p>
          </section>

          <section className="card">
            <h2 className="section-title">{t("sessionHistory")}</h2>
            {asArray(exams.data).length === 0 && <p className="muted">{t("noData")}</p>}
            <ul className="space-y-2">
              {asArray(exams.data).map((entry, index) => {
                const record = asRecord(entry);
                return (
                  <li key={asString(record.id, String(index))} className="flex flex-wrap justify-between gap-2 rounded-lg border border-line p-3 text-sm">
                    <span className="font-semibold">{asString(record.id, String(index))}</span>
                    <span className="muted">{formatDate(record.created_at ?? record.started_at)} · {displayValue(record.score ?? record.status)}</span>
                  </li>
                );
              })}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}

function displayValue(value: unknown, fallback = "—") {
  if (value === undefined || value === null || value === "") return fallback;
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") return String(value);
  return JSON.stringify(value);
}
