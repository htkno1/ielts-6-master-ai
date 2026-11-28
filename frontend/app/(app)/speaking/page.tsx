"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import ScoreBar from "@/components/ScoreBar";
import StrategyPanel from "@/components/StrategyPanel";
import { useI18n } from "@/lib/i18n";
import type { CueCard, SpeakingQuestion, SpeakingResult } from "@/lib/types";
import { asNumber, bandRange, displayValue } from "@/lib/utils";

export default function SpeakingPage() {
  const { t } = useI18n();
  const [part, setPart] = useState("");
  const [questionId, setQuestionId] = useState("");
  const [cueCardId, setCueCardId] = useState("");
  const [transcript, setTranscript] = useState("");
  const [result, setResult] = useState<SpeakingResult | null>(null);
  const [followup, setFollowup] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [audioFilename, setAudioFilename] = useState<string | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const questions = useApiData<SpeakingQuestion[] | { items: SpeakingQuestion[] }>(
    `/speaking/questions${part ? `?part=${encodeURIComponent(part)}` : ""}`,
  );
  const cueCards = useApiData<CueCard[] | { items: CueCard[] }>("/speaking/cue-cards");
  const questionList = Array.isArray(questions.data) ? questions.data : questions.data?.items ?? [];
  const cueList = Array.isArray(cueCards.data) ? cueCards.data : cueCards.data?.items ?? [];
  const question = questionList.find((item) => item.id === questionId) ?? null;
  const cueCard = cueList.find((item) => item.id === cueCardId) ?? null;

  useEffect(() => {
    return () => {
      if (streamRef.current) streamRef.current.getTracks().forEach((track) => track.stop());
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  async function startRecording() {
    setError(null);
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError(t("recordingUnsupported", "Trình duyệt này không hỗ trợ ghi âm."));
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        setAudioUrl((previous) => {
          if (previous) URL.revokeObjectURL(previous);
          return URL.createObjectURL(blob);
        });
        setAudioFilename(`speaking-${Date.now()}.webm`);
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        setRecording(false);
      };
      recorder.start();
      setRecording(true);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Microphone unavailable");
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  }

  function stopRecording() {
    if (recorderRef.current && recorderRef.current.state !== "inactive") recorderRef.current.stop();
    setRecording(false);
  }

  async function submit() {
    if (!questionId) return;
    setBusy(true);
    setError(null);
    setFollowup(null);
    try {
      setResult(await apiPost<SpeakingResult>("/speaking/sessions", {
        part: question?.part ?? asNumber(part, 1) ?? 1,
        question_id: questionId,
        audio_filename: audioFilename ?? undefined,
        transcript: transcript.trim() || undefined,
      }));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Submission failed");
    } finally {
      setBusy(false);
    }
  }

  async function requestFollowup() {
    if (!result?.session_id) return;
    setBusy(true);
    setError(null);
    try {
      const response = await apiPost<{ question?: string }>(`/speaking/sessions/${encodeURIComponent(String(result.session_id))}/followup`);
      setFollowup(displayValue(response.question));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Follow-up failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("speaking")}</h1>
        <p className="muted">
          <BilingualText vi="Ghi âm trên thiết bị hoặc nhập transcript thủ công; không tự tạo transcript giả." en="Record locally or type a transcript manually; transcripts are never fabricated." />
        </p>
      </header>
      <div className="notice" role="note">
        <p>{t("sttNotice")}</p>
        <p className="mt-1">{t("pronunciationNotice")}</p>
      </div>
      <StrategyPanel skill="speaking" />
      {(questions.error || cueCards.error) && <p className="notice" role="alert">{t("errorPrefix")} {questions.error ?? cueCards.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}

      {questions.loading || cueCards.loading ? <Loading /> : (
        <section className="card space-y-4">
          <h2 className="section-title">{t("prompt")}</h2>
          <div className="grid gap-3 md:grid-cols-2">
            <label>
              <span className="label">{t("part")}</span>
              <select className="input" value={part} onChange={(event) => { setPart(event.target.value); setQuestionId(""); }}>
                <option value="">{t("all")}</option>
                <option value="1">Part 1</option>
                <option value="2">Part 2</option>
                <option value="3">Part 3</option>
              </select>
            </label>
            <label>
              <span className="label">{t("question")}</span>
              <select className="input" value={questionId} onChange={(event) => setQuestionId(event.target.value)}>
                <option value="">—</option>
                {questionList.map((item) => (
                  <option key={item.id} value={item.id}>Part {displayValue(item.part)} · {displayValue(item.topic)} — {displayValue(item.question, item.id)}</option>
                ))}
              </select>
            </label>
            <label className="md:col-span-2">
              <span className="label">{t("cueCard")}</span>
              <select className="input" value={cueCardId} onChange={(event) => setCueCardId(event.target.value)}>
                <option value="">—</option>
                {cueList.map((item) => <option key={item.id} value={item.id}>{displayValue(item.topic, item.id)}</option>)}
              </select>
            </label>
          </div>
          {questionList.length === 0 && <p className="muted">{t("noData")}</p>}
          {question && (
            <div className="rounded-lg border border-line bg-surface p-4">
              <p className="whitespace-pre-wrap font-semibold">{question.question ?? question.id}</p>
              {question.vocabulary_hints && <p className="muted mt-2">{t("vocabulary")}: {displayValue(question.vocabulary_hints)}</p>}
              {question.followups && <p className="muted mt-2">{t("followup")}: {displayValue(question.followups)}</p>}
            </div>
          )}
          {cueCard && (
            <div className="rounded-lg border border-line p-4">
              <p className="font-semibold">{cueCard.prompt ?? cueCard.topic ?? cueCard.id}</p>
              <ul className="prose-compact muted mt-2 text-sm">
                {(cueCard.bullet_points ?? []).map((bullet, index) => <li key={index}>{bullet}</li>)}
              </ul>
              <p className="muted">{displayValue(cueCard.preparation_seconds, "—")}s · {displayValue(cueCard.speaking_seconds, "—")}s</p>
            </div>
          )}
        </section>
      )}

      <section className="card space-y-4">
        <h2 className="section-title">
          <BilingualText vi="Ghi âm & transcript" en="Recording & transcript" />
        </h2>
        <div className="flex flex-wrap items-center gap-3">
          <button type="button" className="btn-primary" onClick={() => void startRecording()} disabled={recording}>
            {recording ? t("recording") : t("record")}
          </button>
          <button type="button" className="btn" onClick={stopRecording} disabled={!recording}>{t("stopRecording")}</button>
          <span className="badge" role="status">{recording ? "● " + t("recording") : t("notAvailable")}</span>
        </div>
        {audioUrl && (
          <div className="space-y-1">
            <audio controls src={audioUrl} aria-label={t("recording", "Recording")} className="w-full" />
            <p className="muted">{t("recordingSaved")} {audioFilename}</p>
          </div>
        )}
        <label className="block">
          <span className="label">{t("manualTranscript")}</span>
          <textarea
            className="input min-h-32"
            value={transcript}
            onChange={(event) => setTranscript(event.target.value)}
            placeholder={t("manualTranscript")}
          />
        </label>
        <button type="button" className="btn-primary" disabled={busy || !questionId} onClick={() => void submit()}>
          {busy ? t("saving") : t("submit")}
        </button>
      </section>

      {result && (
        <section className="card space-y-5" aria-live="polite">
          <h2 className="section-title">{t("submitted")}</h2>
          <div className="notice" role="note"><p>{result.disclaimer ?? t("estimateDisclaimer")}</p></div>
          <p className="muted">{t("provider")}: {displayValue(result.provider)} · {t("audioStatus")}: {displayValue(result.stt_status)}</p>
          <div><h3 className="font-bold">{t("transcript")}</h3><p className="muted whitespace-pre-wrap">{result.transcript || t("noData")}</p></div>
          <div><h3 className="font-bold">{t("score")}</h3><p className="muted">{displayValue(result.metrics)}</p></div>
          {result.bands && (
            <div className="grid gap-4 md:grid-cols-2">
              {Object.entries(result.bands).map(([criterion, band]) => (
                <div key={criterion} className="rounded-lg border border-line p-4">
                  <ScoreBar
                    label={criterion}
                    value={asNumber(band.estimated_range?.[0] ?? band.band_range?.[0])}
                    estimated
                    hint={`${t("bandRange")}: ${bandRange(band.estimated_range ?? band.band_range)}`}
                  />
                </div>
              ))}
            </div>
          )}
          <div><h3 className="font-bold">{t("feedback", "Phản hồi")}</h3><p className="muted whitespace-pre-wrap">{displayValue(result.feedback)}</p></div>
          <div><h3 className="font-bold">{t("improvedAnswer", "Câu trả lời cải thiện")}</h3><p className="muted whitespace-pre-wrap">{result.improved_answer || t("noData")}</p></div>
          <div className="grid gap-3 md:grid-cols-2">
            <div><h3 className="font-bold">{t("vocabulary")}</h3><p className="muted">{displayValue(result.vocabulary_suggestions)}</p></div>
            <div><h3 className="font-bold">{t("grammar")}</h3><p className="muted">{displayValue(result.grammar_corrections)}</p></div>
          </div>
          <p className="notice">{result.note_on_pronunciation ?? t("pronunciationNotice")}</p>
          <button type="button" className="btn" disabled={busy || !result.session_id} onClick={() => void requestFollowup()}>
            {busy ? t("saving") : t("followup")}
          </button>
          {followup && <p className="notice-info" role="status">{t("followup")}: {followup}</p>}
        </section>
      )}
    </div>
  );
}
