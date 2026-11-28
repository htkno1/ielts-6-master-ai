# IELTS 6.0 MASTER AI

An adaptive IELTS learning platform: diagnostic placement, structured lessons, practice for all four skills,
AI-assisted feedback, mistake review, spaced repetition, mock examinations, and progress tracking.

> **Important:** Every band number produced by this application is an **AI estimate** or a **practice result**.
> It is not an official IELTS score, no feature guarantees Band 6.0, and no Cambridge IELTS test material is bundled.
> Listening audio is **not generated**: exercises ship with transcripts and become playable only when a learner
> registers a lawfully obtained audio file.

## Live website

- **Live static app:** https://htkno1.github.io/ielts-6-master-ai/
- **Source repository:** https://github.com/htkno1/ielts-6-master-ai

Pushes to `main` run `.github/workflows/deploy-pages.yml`, which installs the frontend, builds a static export with
`NEXT_PUBLIC_OFFLINE_MODE=true`, and publishes `frontend/out` to GitHub Pages. The live build uses the original JSON
datasets bundled under `frontend/public/data`, so Reading/Listening practice, strategies, vocabulary and grammar work
without a server. It is explicitly labelled as offline practice: there is **no hosted backend**, so real accounts,
AI writing/speaking feedback, saved progress, adaptive recommendations and listening audio require running the
FastAPI backend locally (or deploying it to a host with a database). Sign-in on the static site is a clearly marked
demo session only.

To deploy a fork: create a public repo, push `main`, enable **Settings → Pages → Source: GitHub Actions**, and the same
workflow will publish to `https://<owner>.github.io/<repo>/`. If your repo has a different name, update
`NEXT_PUBLIC_BASE_PATH` in `.github/workflows/deploy-pages.yml` to `/<repo-name>`.

## Project layout

```
ielts-6-master-ai/
├── backend/          FastAPI REST API, SQLAlchemy models, Alembic migration, pytest suite
├── ai_engine/        LLM provider abstraction, offline mock, writing/speaking assessment, adaptive engine
├── rag/              Chunking, deterministic embeddings, vector search, sourced seed guides
├── database/         Idempotent seed CLI and backup guidance
├── datasets/         Original vocabulary, grammar, reading, listening, writing, speaking, roadmap, exams
├── frontend/         Next.js + TypeScript + Tailwind UI (Vietnamese-first, English secondary)
├── tests/            Playwright end-to-end specification
├── docs/             Architecture, API, testing, deployment, curriculum notes, internal contract
├── docker-compose.yml
└── .env.example
```

## Quick start (local, no Docker required)

Requirements: Python 3.11+ and Node.js 20+. The commands below use PowerShell.

```powershell
cd ielts-6-master-ai
Copy-Item .env.example .env
# Edit .env and set SECRET_KEY. OPENAI_API_KEY is optional; without it the offline mock is used.

python -m pip install -r backend\requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

In a second terminal:

```powershell
cd ielts-6-master-ai\frontend
npm install
npm run dev
```

Open http://localhost:3000. The API docs are at http://localhost:8000/docs.

The API creates a local SQLite database at `backend/data/ielts.db` and seeds content on first startup.
To seed without starting the server:

```powershell
$env:PYTHONPATH = ".;backend"
python -m database.seed
```

## Docker Compose (PostgreSQL)

```powershell
Copy-Item .env.example .env
# Set POSTGRES_PASSWORD and SECRET_KEY in .env
docker compose up --build
```

`backend` applies Alembic migrations, then serves the API; `frontend` serves the Next.js app on port 3000.

## What works today

- Registration, login, JWT authorization, bcrypt password hashing, validation, rate limiting, structured logs.
- Diagnostic questionnaire with per-skill AI ranges, confidence labels, strengths/weaknesses, priorities and a 7-day schedule.
- Four-stage roadmap, lessons, lesson completion, adaptive `next` recommendation with recurring-mistake priority.
- A 30-entry strategy library (`datasets/strategies/question_types.json`) giving each question type a Vietnamese rule,
  numbered solving steps, common traps and (for Writing) chart/letter/essay variants. It is served by
  `GET /api/v1/knowledge/strategies`, shown in every skill page, attached to exercise questions and graded results,
  and indexed into the RAG knowledge base with sources. This is practice guidance, not official IELTS rules.
- Listening: four sections, transcript-study mode, answer checking, keyword/distractor/spelling notes, audio asset registration API.
- Reading: five original passages, nine question types, answer keys, evidence, explanations, vocabulary and paraphrase analysis.
- Writing: 15 prompts (Academic Task 1, GT letters, five Task 2 types), four-criteria AI feedback with corrections and a generated exercise.
- Speaking: Part 1/2/3 question bank, cue cards, post-response feedback, filler analysis, follow-up questions, recordings stored locally.
- Vocabulary (72 words across 12 topics) with SM-2-lite spaced repetition; 12 grammar topics with 36 auto-gradable exercises.
- Two mock exams with server-side timers, answer persistence, submission analysis and history.
- Dashboard with estimated-vs-verified labels, streak, hours, mistakes, weekly practice chart, target progress.
- RAG knowledge base with ingestion, metadata-filtered retrieval, source attribution and six original paraphrased guides.

## Honest limitations

| Area | Limitation |
|---|---|
| AI feedback | With no `OPENAI_API_KEY`, deterministic offline heuristics run. They provide evidence-based guidance, not examiner-level marking. With a key, the OpenAI adapter is used and its output is merged onto the deterministic baseline. |
| Listening audio | No audio files are generated or bundled. Without registered audio, listening practice is transcript study and is labelled as such. |
| Speech-to-text | No STT provider is configured by default. Learners supply a transcript; recorded audio is stored locally and the API reports `stt_status` honestly. |
| Pronunciation | No acoustic analysis is performed, so pronunciation feedback explicitly states that no audio analysis was done. |
| Charts | Academic Task 1 charts are described with original text data instead of images. |
| Official scores | Not available. Only official test providers issue IELTS results. |
| Rate limiting | In-memory, per-process. Use a shared store for multi-worker deployments. |

## Verification

```powershell
cd ielts-6-master-ai\backend
python -m pytest -q
```

See `docs/testing.md` for frontend type-check/build and Playwright instructions, and `docs/deployment.md` for production notes.

## License and content provenance

All bundled exercises, passages, prompts and knowledge guides are original or paraphrased from publicly described
IELTS formats. See `datasets/README.md`. No Cambridge IELTS collection or other copyrighted test bank is included.
