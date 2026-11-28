# rag

Dependency-light retrieval over local study notes. No vector database, model
download or network access is required.

## Public API

```python
from rag import (
    chunk_document, embed, cosine_similarity, search_chunks,
    build_context, format_sources, seed_documents,
)

docs = seed_documents()
chunks = []
for doc in docs:
    for part in chunk_document(doc["content"], chunk_size=800, overlap=100):
        chunks.append({**part, **{k: doc[k] for k in ("title", "source", "metadata")}})

hits = search_chunks(chunks, "missing articles and people is", top_k=3,
                     metadata_filter={"verified": False})
context = build_context(hits)
citations = format_sources(hits)
```

## Behaviour and configuration

- `chunk_document(content, chunk_size=800, overlap=100)` prefers paragraph
  boundaries, falls back to sentence boundaries and finally word wrapping.
  `chunk_index` is **zero-based**; chunks may overlap by up to `overlap`
  characters. Empty content returns `[]`.
- `embed(text)` produces a deterministic 512-dimensional hashed bag-of-words
  vector using BLAKE2b, with L2 normalisation. English and Vietnamese words are
  lowercased, stopword-filtered and also indexed in unaccented form so
  `tieng` can match `tiếng`. `cosine_similarity(a, b)` returns `0.0` for empty
  vectors.
- `search_chunks(chunks, query, top_k=5, metadata_filter=None)` accepts chunks
  with `text` (or `content`), optional `title`, `source`, `metadata` and
  `chunk_index`. Metadata filtering uses exact key/value equality and checks
  `metadata` before top-level fields. Chunks without any shared token with a
  non-empty query get score `0` and are excluded; chunks with score `<= 0` are
  only returned for an empty/token-less query. Results include `text`, `score`,
  `title`, `source`, `metadata` and `chunk_index`.
- `build_context(results)` creates a numbered source block; `format_sources`
  creates one citation line per result.
- `seed_documents()` returns six original paraphrased guides: writing criteria,
  speaking criteria, skimming/scanning, paraphrasing, common grammar errors for
  Vietnamese learners and task types. Every document carries the provenance
  string `Original internal guide based on publicly described IELTS criteria
  (paraphrased; not official wording)` and metadata
  `{kind, language, verified: false}`.

## Limitations

- Hashed bag-of-words vectors capture lexical overlap, not true semantics;
  paraphrases with no shared token will not be retrieved.
- Collision noise is suppressed by requiring token overlap, but ranking is
  approximate and should not be presented as a verified relevance judgement.
- All seed content is internal paraphrase, explicitly **not official IELTS
  descriptor wording** and marked `verified: false`. Do not present it as
  official rules; add licensed/verified sources before production use.
- The index is rebuilt per call; it is intended for small seed/demo corpora.
