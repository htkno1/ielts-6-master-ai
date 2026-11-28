"use client";

import Link from "next/link";
import { useApiData } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { DashboardData, WeeklyData } from "@/lib/types";
import { asNumber, bandRange, displayValue, weekSeries, asArray, asRecord, asString } from "@/lib/utils";
import StatCard from "@/components/StatCard";
import ScoreBar from "@/components/ScoreBar";
import Sparkline from "@/components/Sparkline";
import Loading from "@/components/Loading";
import BilingualText from "@/components/BilingualText";

function numberOrDash(value: number | null | undefined, suffix = "") {
  return value === null || value === undefined ? "—" : `${value}${suffix}`;
}

export default function DashboardPage() {
  const { t } = useI18n();
  const dashboard = useApiData<DashboardData>("/dashboard");
  const weekly = useApiData<WeeklyData>("/dashboard/weekly");
  const loading = dashboard.loading || weekly.loading;
  const error = dashboard.error ?? weekly.error;
  const data = dashboard.data;
  const estimated = asNumber(data?.estimated_band);
  const verified = asNumber(data?.verified_band);
  const target = asNumber(data?.target_band);
  const estimatedRange = data ? bandRange((data as Record<string, unknown>).estimated_band_range) : "—";
  const series = weekSeries(weekly.data);

  const weeklyHours = asNumber(weekly.data?.learning_hours ?? weekly.data?.total_hours);
  const skillRows = asArray(data?.skill_estimates).map((entry, index) => {
    const row = asRecord(entry);
    return {
      key: asString(row.skill ?? row.key, `skill-${index}`),
      range: bandRange(row.estimated_range ?? row.band_range),
      confidence: asString(row.confidence, "—"),
    };
  });

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-black">{t("dashboard")}</h1>
          <p className="muted">
            <BilingualText vi="Tổng quan dữ liệu thực tế từ máy chủ của bạn." en="An overview of real data from your server." />
          </p>
        </div>
        <Link href="/diagnostic" className="btn-primary">{t("startDiagnostic")}</Link>
      </header>

      <div className="notice" role="note">
        <p className="font-semibold">{t("estimated")} ≠ {t("verified")}</p>
        <p className="mt-1">{t("estimateDisclaimer")}</p>
      </div>

      {error && (
        <div className="notice" role="alert">
          <p>{t("errorPrefix")} {error}</p>
          <p className="mt-1">{t("backendOffline")}</p>
          <button type="button" className="btn mt-3" onClick={() => { dashboard.reload(); weekly.reload(); }}>{t("retry")}</button>
        </div>
      )}

      {loading ? <Loading /> : (
        <>
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-label={t("dashboard")}>
            <StatCard label={t("estimated")} value={estimated !== null ? estimated.toFixed(1) : numberOrDash(estimated)} kind="estimated" hint={`${t("bandRange")}: ${estimatedRange}`} />
            <StatCard label={t("verified")} value={verified !== null ? verified.toFixed(1) : "—"} kind="verified" hint={verified === null ? t("notAvailable") : undefined} />
            <StatCard label={t("streak")} value={numberOrDash(asNumber(data?.streak_days))} />
            <StatCard label={t("weeklyHours")} value={numberOrDash(weeklyHours)} hint={t("hours")} />
            <StatCard label={t("vocabularyCount")} value={numberOrDash(asNumber(data?.vocabulary_count))} />
            <StatCard label={t("grammarMastered")} value={numberOrDash(asNumber(data?.grammar_mastered))} />
            <StatCard label={t("openMistakes")} value={numberOrDash(asNumber(data?.mistakes_open))} />
            <StatCard label={t("targetBand")} value={numberOrDash(target, target !== null ? undefined : "")} />
          </section>

          <section className="card space-y-5">
            <h2 className="section-title">{t("targetProgress")}</h2>
            <ScoreBar
              label={t("estimated")}
              value={estimated}
              estimated
              hint={target !== null ? `${t("targetBand")}: ${target.toFixed(1)} · ${t("estimated")} ${t("estimateDisclaimer")}` : undefined}
            />
            {data?.target_progress !== undefined && (
              <p className="muted">{t("targetProgress")}: {displayValue(data.target_progress)}</p>
            )}
          </section>

          <section className="card">
            <h2 className="section-title">{t("weeklyHours")}</h2>
            <Sparkline points={series} ariaLabel={`${t("weeklyHours")}: ${series.map((p) => `${p.label} ${p.value}`).join(", ")}`} />
          </section>

          {skillRows.length > 0 && (
            <section className="card">
              <h2 className="section-title">{t("profile")}</h2>
              <div className="space-y-4">
                {skillRows.map((row) => (
                  <div key={row.key} className="flex items-center justify-between gap-4 border-b border-line py-2 last:border-0">
                    <span className="font-semibold capitalize">{row.key}</span>
                    <span className="text-right text-sm text-muted">
                      {row.range} · {t("confidence")}: {row.confidence}
                      <span className="ml-2 text-warn">{t("estimated")}</span>
                    </span>
                  </div>
                ))}
              </div>
            </section>
          )}

          {!error && !data && <p className="muted">{t("noData")}</p>}
        </>
      )}
    </div>
  );
}
