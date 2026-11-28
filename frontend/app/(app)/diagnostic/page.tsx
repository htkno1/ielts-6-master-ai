"use client";

import { useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import AudioNotice from "@/components/AudioNotice";
import Loading from "@/components/Loading";
import { useI18n } from "@/lib/i18n";
import type { DiagnosticItem, DiagnosticProfile, DiagnosticQuestions } from "@/lib/types";
import { asString, bandRange, displayValue, optionsList } from "@/lib/utils";

export default function DiagnosticPage() {
  const { t } = useI18n();
  const questions = useApiData<DiagnosticQuestions>("/diagnostic/questions");
  const latest = useApiData<DiagnosticProfile | null>("/diagnostic/latest");
  const [values, setValues] = useState<Record<string, string>>({});
  const [result, setResult] = useState<DiagnosticProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const profile = result ?? latest.data;
  const sections = questions.data?.sections ?? [];

  function setAnswer(id: string, value: string) {
    setValues((previous) => ({ ...previous, [id]: value }));
  }

  function renderItem(item: DiagnosticItem) {
    const options = optionsList(item.options);
    const value = values[item.id] ?? "";
    const isText = ["writing", "speaking"].includes(asString(item.skill)) || options.length === 0;
    return (
      <li key={item.id} className="rounded-lg border border-line p-4">
        <p className="font-semibold">{item.prompt || item.id}</p>
        {item.skill && <p className="chip mt-2">{asString(item.skill)} · {asString(item.type, t("question"))}</p>}
        {item.audio_status && (
          <div className="mt-3"><AudioNotice status={item.audio_status} transcriptAvailable={Boolean(item.note)} /></div>
        )}
        {item.note && <p className="muted mt-2">{item.note}</p>}
        {isText ? (
          <label className="mt-3 block">
            <span className="sr-only">{t("answer")} — {item.id}</span>
            <textarea
              className="input min-h-24"
              value={value}
              onChange={(event) => setAnswer(item.id, event.target.value)}
              placeholder={t("answer")}
            />
          </label>
        ) : (
          <fieldset className="mt-3 space-y-2">
            <legend className="sr-only">{t("answer")} — {item.id}</legend>
            {options.map((option) => (
              <label key={option.value} className="flex items-start gap-2 text-sm">
                <input
                  type="radio"
                  name={item.id}
                  checked={value === option.value}
                  onChange={() => setAnswer(item.id, option.value)}
                  className="mt-1 accent-teal-700"
                />
                <span>{option.label}</span>
              </label>
            ))}
          </fieldset>
        )}
      </li>
    );
  }

  async function submit() {
    setBusy(true);
    setError(null);
    const answers = Object.entries(values)
      .filter(([, value]) => value.trim() !== "")
      .map(([item_id, value]) => ({ item_id, value }));
    const findText = (skill: string) =>
      sections.flatMap((section) => section.items).find((item) => asString(item.skill) === skill)?.id;
    try {
      const response = await apiPost<DiagnosticProfile>("/diagnostic/submit", {
        answers,
        writing_text: values[findText("writing") ?? ""] || undefined,
        speaking_transcript: values[findText("speaking") ?? ""] || undefined,
      });
      setResult(response);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Submission failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("diagnostic")}</h1>
        <p className="muted">
          <BilingualText vi="Các câu hỏi được nhóm theo kỹ năng; phần nghe dùng transcript khi chưa có audio." en="Questions are grouped by skill; listening uses transcripts when audio is unavailable." />
        </p>
      </header>

      {questions.error && <p className="notice" role="alert">{t("errorPrefix")} {questions.error}</p>}
      {questions.loading ? <Loading /> : (
        <form
          onSubmit={(event) => { event.preventDefault(); void submit(); }}
          className="space-y-6"
        >
          {questions.data?.disclaimer && <div className="notice">{questions.data.disclaimer}</div>}
          {sections.length === 0 && <p className="muted">{t("noData")}</p>}
          {sections.map((section, index) => (
            <section key={section.key ?? index} className="card">
              <h2 className="section-title">{section.title || section.key || t("section")}</h2>
              {section.description && <p className="muted mb-4">{section.description}</p>}
              <ul className="space-y-4">{section.items.map(renderItem)}</ul>
            </section>
          ))}
          <button type="submit" className="btn-primary" disabled={busy || sections.length === 0}>
            {busy ? t("saving") : t("submit")}
          </button>
        </form>
      )}
      {error && <p className="notice" role="alert">{error}</p>}

      {profile && (
        <section className="card space-y-5" aria-live="polite">
          <h2 className="section-title">{t("profile")}</h2>
          <div className="notice">
            <p>{profile.disclaimer ?? t("estimateDisclaimer")}</p>
          </div>
          {profile.estimates && (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {Object.entries(profile.estimates).map(([skill, estimate]) => (
                <div key={skill} className="rounded-lg border border-line p-4">
                  <p className="text-xs font-bold uppercase tracking-wide text-muted">{skill}</p>
                  <p className="mt-1 text-xl font-black tabular-nums">{bandRange(estimate.estimated_range ?? estimate.band_range)}</p>
                  <p className="text-xs text-warn">{t("confidence")}: {asString(estimate.confidence, "—")} · {t("estimated")}</p>
                </div>
              ))}
            </div>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <h3 className="font-bold">{t("strengths")}</h3>
              <p className="muted">{displayValue(profile.strengths)}</p>
            </div>
            <div>
              <h3 className="font-bold">{t("weaknesses")}</h3>
              <p className="muted">{displayValue(profile.weaknesses)}</p>
            </div>
            <div>
              <h3 className="font-bold">{t("errorPatterns")}</h3>
              <p className="muted">{displayValue(profile.error_patterns)}</p>
            </div>
            <div>
              <h3 className="font-bold">{t("priorities")}</h3>
              <p className="muted">{displayValue(profile.priorities)}</p>
            </div>
          </div>
          {profile.schedule !== undefined && (
            <div>
              <h3 className="font-bold">{t("schedule")}</h3>
              <p className="muted">{displayValue(profile.schedule)}</p>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
