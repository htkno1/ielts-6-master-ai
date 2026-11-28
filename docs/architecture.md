# Architecture

## System shape

```
Browser (Next.js)
   │  REST + Bearer JWT
   ▼
FastAPI (/api/v1) ──► services/catalog.py (dataset JSON, answer keys)
   │                  services/diagnostic.py, practice.py, seed.py
   ├─► SQLAlchemy models ──► SQLite (dev/test) or PostgreSQL (prod)
   ├─► ai_engine (LLM abstraction, assessments, adaptive recommender, SRS)
   └─► rag (chunk → hash embedding → cosine search with source attribution)
```

Boundaries are deliberate:

- `ai_engine` and `rag` are plain Python packages with no FastAPI or database imports. They are unit-testable offline.
- `backend/app/services/*` loads original content from `datasets/` and grades objective answers deterministically.
- `backend/app/api/*` handles HTTP concerns, persistence, authorization and error mapping.
- `frontend` consumes only the documented REST contract in `docs/CONTRACT.md`.

## Request flow examples

**Diagnostic:** questions from `datasets/diagnostic/questions.json` → objective items graded by answer key; writing/speaking
text analysed for length, diversity and structure; unavailable evidence yields `estimated_range: null` rather than an invented band.
The profile stores both `estimates` and a prominent `disclaimer`.

**Writing:** prompt lookup → `assess_writing` deterministic baseline (word/paragraph counts, discourse markers, lexical
diversity, grammatical patterns) → optional LLM JSON refinement when a key is configured → persist `WritingSubmission` +
`Assessment` → store each issue as a `Mistake` for later review and adaptive prioritisation.

**Speaking:** transcript (typed or from a configured STT adapter) → metrics (filler counts, WPM, lexical diversity) →
`assess_speaking` post-response only → persist `SpeakingSession`. Follow-up questions never reveal suggested answers
before the learner answers.

**Adaptive recommendation:** recent `Attempt`s, open `Mistake`s with occurrence counts, profile weaknesses and overdue
`VocabularyReview`s are passed to `recommend_next`. Recurring mistakes and low recent accuracy outrank mastered skills.

**Mock exam:** server sets `ends_at`; `PUT` answers persists with `flag_modified` (JSON columns are not tracked by in-place
mutation); submit grades objective sections, marks writing/speaking for manual review and stores an `Attempt`.

## Data model

25 model tables (plus Alembic's own version table) cover users, learner profiles, courses/modules/lessons/exercises/questions/answers, attempts, assessments,
writing submissions, speaking sessions, listening sessions, vocabulary + reviews, grammar topics, mistakes, learning
plans, progress records, study sessions, knowledge documents/chunks, exams/exam sessions and audio assets.
Foreign keys cascade from `users`. Indexes cover email, attempt history, mistakes, review due dates and lesson progress.

## Security

- Passwords: bcrypt; tokens: HS256 JWT with `SECRET_KEY` (ephemeral dev fallback with a loud warning).
- Pydantic request validation, CORS allow-list, security headers, in-memory sliding-window rate limit.
- Errors return generic messages; exception details go to structured JSON logs only.
- Uploaded audio paths must resolve inside the project root and cannot be arbitrary filesystem paths.
- Secrets come from environment variables / `.env` only; `.env` is gitignored.

## Why SQLite + PostgreSQL

SQLite is the zero-config default for local development and tests. The same models and migration work on PostgreSQL
via `DATABASE_URL`; `docker-compose.yml` selects PostgreSQL. `aware()`/`naive_utc()` helpers normalise datetime
timezones across both backends.
