"""In-memory search over chunks using deterministic hashed embeddings."""

from __future__ import annotations

from typing import Any, Iterable, Mapping

from .embeddings import cosine_similarity, embed, tokenize


def _text_of(chunk: Mapping[str, Any]) -> str:
    for key in ("text", "content", "body"):
        value = chunk.get(key)
        if isinstance(value, str):
            return value
    return ""


def _metadata_of(chunk: Mapping[str, Any]) -> dict[str, Any]:
    metadata = chunk.get("metadata")
    if isinstance(metadata, dict):
        return dict(metadata)
    return {}


def _value_of(chunk: Mapping[str, Any], metadata: dict[str, Any], key: str) -> Any:
    if key in metadata:
        return metadata[key]
    return chunk.get(key)


def search_chunks(
    chunks: Iterable[dict[str, Any]],
    query: str,
    top_k: int = 5,
    metadata_filter: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Rank chunks by cosine similarity with exact metadata filtering.

    A chunk with no shared token with a non-empty query is assigned score 0 and
    excluded. Chunks with score <= 0 are only returned when the query itself
    has no usable tokens.
    """
    try:
        limit = max(1, int(top_k))
    except (TypeError, ValueError):
        limit = 5
    query_text = str(query or "")
    query_tokens = set(tokenize(query_text))
    query_vector = embed(query_text)
    wanted = metadata_filter if isinstance(metadata_filter, dict) else {}

    results: list[dict[str, Any]] = []
    for chunk in chunks or []:
        if not isinstance(chunk, Mapping):
            continue
        metadata = _metadata_of(chunk)
        if any(_value_of(chunk, metadata, key) != value for key, value in wanted.items()):
            continue
        text = _text_of(chunk)
        score = cosine_similarity(query_vector, embed(text))
        if query_tokens and not (query_tokens & set(tokenize(text))):
            score = 0.0
        if query_tokens and score <= 0.0:
            continue
        results.append(
            {
                "text": text,
                "score": round(float(score), 6),
                "title": str(chunk.get("title") or metadata.get("title") or "Untitled"),
                "source": str(chunk.get("source") or metadata.get("source") or ""),
                "metadata": metadata,
                "chunk_index": chunk.get("chunk_index", 0),
            }
        )

    results.sort(
        key=lambda item: (
            -item["score"],
            str(item["chunk_index"]),
            item["title"],
        )
    )
    return results[:limit]


def build_context(results: Iterable[dict[str, Any]]) -> str:
    """Build a numbered source block suitable for a prompt."""
    blocks: list[str] = []
    for index, result in enumerate(results or [], start=1):
        title = result.get("title") or "Untitled"
        source = result.get("source") or "unknown source"
        text = result.get("text") or ""
        blocks.append(f"[{index}] {title}\nSource: {source}\n{text}")
    return "\n\n".join(blocks)


def format_sources(results: Iterable[dict[str, Any]]) -> list[str]:
    """Return one human-readable citation line per search result."""
    lines: list[str] = []
    for index, result in enumerate(results or [], start=1):
        title = result.get("title") or "Untitled"
        source = result.get("source") or "unknown source"
        score = result.get("score", 0.0)
        try:
            score_text = f"{float(score):.3f}"
        except (TypeError, ValueError):
            score_text = str(score)
        lines.append(f"[{index}] {title} — {source} (score {score_text})")
    return lines
