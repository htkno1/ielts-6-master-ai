# ai_engine

Offline-first assessment and adaptive-learning helpers. This package does not
import anything from `backend/` and works with Python 3.13.

## Configuration

```python
import os
from ai_engine.llm import get_llm_provider

# No key -> deterministic offline MockProvider
mock = get_llm_provider()                       # provider="auto", api_key=None

# With a key -> OpenAIProvider (key supplied by caller, never hardcoded)
llm = get_llm_provider(
    provider="openai",
    api_key=os.environ.get("OPENAI_API_KEY"),
    model="gpt-4o-mini",                        # default
    base_url=None,                              # default https://api.openai.com/v1
)
```

`OpenAIProvider` calls `POST {base_url}/chat/completions` with `httpx`, a 20-second
timeout and a bearer key passed only in the constructor. It never raises: on a
timeout, HTTP error, or malformed response it returns a string beginning with
`[LLM_ERROR]` and `is_available()` becomes `False`. Unknown provider names and
`provider="openai"` without a key fall back to the mock. The fallback reason is
stored on `MockProvider.note` — surface it to users rather than pretending a
real model replied.

## Mock behaviour

`MockProvider` requires no network and is deterministic. It recognises two
structured prompt markers used by the assessment modules:

- `WRITING_ASSESSMENT_JSON` → strict JSON with criteria rationales, strengths,
  issue examples and a short revision hint.
- `SPEAKING_ASSESSMENT_JSON` → strict JSON with transcript-derived feedback,
  vocabulary upgrades, an after-the-response practice answer, and an explicit
  statement that pronunciation was not assessed.

Any other prompt gets a concise offline heuristic completion. The mock never
claims an official IELTS score and never replaces the deterministic evidence
computed from the learner's own text.

## Assessment

- `assess_writing(prompt=..., task_type=..., essay=..., provider=...)` computes
  word/paragraph counts, discourse markers, type-token ratio, sentence-length
  variation and concrete error patterns (repeated *very*, *I think*, missing
  articles, *people is*, double spaces, missing capitals, long run-on sentences).
  It returns four half-band criteria ranges with evidence-based rationales,
  issues, up to five corrected sentences, paragraph analysis, an exercise built
  from the learner's own mistakes, a disclaimer and the provider name.
- `assess_speaking(part=..., question=..., transcript=..., filler_counts=...,
  words_per_minute=..., provider=...)` is **post-response only**. Very short
  transcripts are reported as `insufficient speech evidence` with low confidence
  and a wide, explicitly non-predictive band range. Long or unusually polished
  answers receive a memorisation-risk note. `improved_answer` is a practice
  reference to use *after* answering, not a script to memorise.
- `analyze_error_patterns(mistakes)` groups recurring errors by type with
  counts, up to three examples and a Vietnamese priority note.

When a provider is available, assessment requests strict JSON and merges only
well-formed fields into the deterministic baseline. Parse failures and
provider errors silently leave the baseline unchanged.

## Adaptive helpers

- `classify_mistake(text, context="")` matches English/Vietnamese keywords to
  seven categories; the default is `comprehension`.
- `schedule_review(current_interval=..., repetitions=..., rating=...)` implements
  SM-2-lite: ratings below 3 reset repetitions and schedule tomorrow, otherwise
  intervals grow 1 → 6 → rating-scaled multiples. `due_at` is an ISO-8601 UTC
  string ending in `Z`.
- `recommend_next(profile=..., attempts=..., mistakes=..., vocabulary=...,
  target_band=6.0)` scores skills by recent accuracy trend, mistake recurrence,
  overdue vocabulary and declared weaknesses. Recurring weaknesses outrank
  mastered skills. IDs follow the dataset naming convention (`lesson_001`,
  `read_001`, `listen_001`, ...).

## Limitations

- All bands are **practice estimates**, never official IELTS results.
- Pronunciation cannot be evaluated from a transcript; no audio analysis is
  performed here and the pronunciation range deliberately spans the full scale.
- Filler analysis uses supplied counts (or a small transcript regex) and cannot
  detect real pauses, hesitation length or intonation.
- Hashing-based feedback is lexical and mechanical: it cannot fully judge
  meaning, register or discourse quality.
- The OpenAI adapter has no retry/backoff and no token accounting; callers
  should treat it as a thin transport layer.

Run `python -m ai_engine.selftest` from the project root to exercise all
offline paths.
