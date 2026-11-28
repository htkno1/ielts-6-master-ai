"use client";

import { useState, type FormEvent } from "react";
import { ApiError, apiGet, apiPost, useApiData } from "@/lib/api";
import BilingualText from "@/components/BilingualText";
import Loading from "@/components/Loading";
import MasterMethodPanel from "@/components/MasterMethodPanel";
import { useI18n } from "@/lib/i18n";
import type { KnowledgeDocument, KnowledgeSearchResult } from "@/lib/types";
import { displayValue, formatDate } from "@/lib/utils";

export default function KnowledgePage() {
  const { t } = useI18n();
  const documents = useApiData<KnowledgeDocument[] | { items: KnowledgeDocument[] }>("/knowledge/documents");
  const [form, setForm] = useState({ title: "", source: "", content: "", metadata: "{}" });
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<KnowledgeSearchResult[] | null>(null);
  const [context, setContext] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"ingest" | "search" | null>(null);

  const list = Array.isArray(documents.data) ? documents.data : documents.data?.items ?? [];

  async function ingest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy("ingest");
    setError(null);
    setMessage(null);
    try {
      let metadata: unknown = {};
      try {
        metadata = JSON.parse(form.metadata || "{}");
      } catch {
        throw new ApiError(t("invalidJson", "Metadata phải là JSON hợp lệ."));
      }
      await apiPost<KnowledgeDocument>("/knowledge/documents", {
        title: form.title,
        source: form.source,
        content: form.content,
        metadata,
      });
      setMessage(`${t("submitted")}: ${form.title}`);
      setForm({ title: "", source: "", content: "", metadata: "{}" });
      documents.reload();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Ingest failed");
    } finally {
      setBusy(null);
    }
  }

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!query.trim()) return;
    setBusy("search");
    setError(null);
    setResults(null);
    setContext(null);
    try {
      const response = await apiPost<KnowledgeSearchResult[] | { results: KnowledgeSearchResult[] }>("/knowledge/search", {
        query,
        top_k: 5,
      });
      setResults(Array.isArray(response) ? response : response.results ?? []);
      const contextResponse = await apiGet<{ context?: string } | string>(`/knowledge/context?query=${encodeURIComponent(query)}`);
      setContext(typeof contextResponse === "string" ? contextResponse : contextResponse?.context ?? null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Search failed");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-black">{t("knowledge")}</h1>
        <p className="muted">
          <BilingualText vi="Tài liệu gốc/đã diễn giải, tìm kiếm theo ngữ nghĩa và hiển thị nguồn dẫn." en="Original and paraphrased documents with semantic search and visible provenance." />
        </p>
      </header>
      <MasterMethodPanel />
      {documents.error && <p className="notice" role="alert">{t("errorPrefix")} {documents.error}</p>}
      {error && <p className="notice" role="alert">{error}</p>}
      {message && <p className="notice-info" role="status">{message}</p>}

      <section className="card">
        <h2 className="section-title">{t("ingestDocument")}</h2>
        <form onSubmit={(event) => void ingest(event)} className="grid gap-3 md:grid-cols-2">
          <label>
            <span className="label">{t("title")}</span>
            <input className="input" required value={form.title} onChange={(event) => setForm((prev) => ({ ...prev, title: event.target.value }))} />
          </label>
          <label>
            <span className="label">{t("source")}</span>
            <input className="input" required value={form.source} onChange={(event) => setForm((prev) => ({ ...prev, source: event.target.value }))} />
          </label>
          <label className="md:col-span-2">
            <span className="label">{t("content")}</span>
            <textarea className="input min-h-32" required value={form.content} onChange={(event) => setForm((prev) => ({ ...prev, content: event.target.value }))} />
          </label>
          <label className="md:col-span-2">
            <span className="label">{t("metadata")}</span>
            <input className="input" value={form.metadata} onChange={(event) => setForm((prev) => ({ ...prev, metadata: event.target.value }))} />
          </label>
          <div className="md:col-span-2">
            <button type="submit" className="btn-primary" disabled={busy === "ingest"}>{busy === "ingest" ? t("saving") : t("submit")}</button>
          </div>
        </form>
      </section>

      <section className="card">
        <h2 className="section-title">{t("searchKnowledge")}</h2>
        <form onSubmit={(event) => void search(event)} className="flex flex-wrap gap-3">
          <label className="min-w-64 flex-1">
            <span className="sr-only">{t("searchKnowledge")}</span>
            <input className="input" value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t("searchKnowledge")} />
          </label>
          <button type="submit" className="btn-primary" disabled={busy === "search" || !query.trim()}>{busy === "search" ? t("saving") : t("search")}</button>
        </form>
        {results && (
          <div className="mt-5 space-y-3" aria-live="polite">
            <h3 className="font-bold">{t("sources")}</h3>
            {results.length === 0 && <p className="muted">{t("noData")}</p>}
            {results.map((result, index) => (
              <article key={`${result.document_id ?? result.title ?? "result"}-${index}`} className="rounded-lg border border-line p-4">
                <div className="flex flex-wrap gap-2 text-xs">
                  <span className="chip">{t("scoreLabel")}: {displayValue(result.score)}</span>
                  <span className="chip">{t("source")}: {displayValue(result.source)}</span>
                  <span className="chip">{t("title")}: {displayValue(result.title)}</span>
                  <span className="chip">{t("provenance")}: {displayValue(result.metadata)}</span>
                  {result.chunk_index !== undefined && <span className="chip">Chunk {result.chunk_index}</span>}
                </div>
                <p className="muted mt-2 whitespace-pre-wrap">{result.text ?? t("noData")}</p>
              </article>
            ))}
            {context && (
              <details className="rounded-lg border border-line p-4">
                <summary className="cursor-pointer font-semibold">{t("content")}</summary>
                <p className="muted mt-2 whitespace-pre-wrap">{context}</p>
              </details>
            )}
          </div>
        )}
      </section>

      <section>
        <h2 className="section-title">{t("documents")}</h2>
        {documents.loading ? <Loading /> : (
          <>
            {list.length === 0 && <p className="muted">{t("noData")}</p>}
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {list.map((document) => (
                <article key={document.id} className="card space-y-2">
                  <h3 className="font-bold">{document.title ?? document.id}</h3>
                  <p className="muted text-xs">{t("source")}: {displayValue(document.source)} · {formatDate(document.created_at)}</p>
                  <p className="muted line-clamp-4 whitespace-pre-wrap">{document.content ?? t("noData")}</p>
                  <p className="muted text-xs">{t("provenance")}: {displayValue(document.metadata)}</p>
                </article>
              ))}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
