# Testing

## Backend unit + integration tests (pytest)

From `backend/` with Python 3.11+ and the packages from `backend/requirements.txt`:

```powershell
python -m pytest -q
```

Coverage includes: health, registration/login/JWT/validation, diagnostic estimation rules, reading and listening
grading with mistake recording, no-audio guarantees, writing and speaking AI feedback shapes and disclaimers,
exam timers/answer persistence/submission, dashboard labels, RAG source attribution, mistake classification, SRS,
adaptive recommendation and the offline LLM adapter. Tests use a temporary SQLite database and never call external APIs.

Coverage now also checks that every Reading, Listening, Writing and Speaking question type has a rule and solving
steps, that the strategy endpoint filters correctly, that methods appear on questions and graded results, that the
four strategy guides are retrievable, that all six master-method guides are complete and searchable, that the quick
reference covers every Reading type, and that evidence locations resolve to real sentences/transcript lines.
Last verified in this workspace: **42 passed** (one harmless Starlette/TestClient deprecation warning).

## AI engine self-test

From the project root:

```powershell
$env:PYTHONPATH = "."
python -m ai_engine.selftest
```

Runs all offline adapters and assessment/recommendation/RAG paths without network access.

## Frontend type check, lint and build

From `frontend/` (Node 20+):

```powershell
npm install
npm run typecheck
npm run lint
npm run build
```

Last verified in this workspace: `tsc --noEmit` exit 0, ESLint 0 errors/0 warnings, `next build` compiled and
generated 19 static pages. No backend was needed for the build; pages show explicit connection errors at runtime
when the API is unavailable.

## Playwright end-to-end tests

Start both services first, then from `tests/`:

```powershell
npm install
npx playwright install chromium
npm run test:e2e
```

Override endpoints with `E2E_BASE_URL` (frontend, default `http://localhost:3000`) and `E2E_API_URL`
(backend, default `http://localhost:8000/api/v1`). The suite registers a unique learner, checks the landing page,
login, protected-route redirect, diagnostic submission and disclaimer. Browser installation requires network access;
the suite was **not executed** in this workspace because Chromium was not installed. Do not report it as passing
without running it.
