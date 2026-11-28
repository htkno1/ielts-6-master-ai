# REST API

Base URL: `http://localhost:8000/api/v1`. Interactive docs: `/docs`.
All endpoints except `/health`, `/auth/register` and `/auth/login` require `Authorization: Bearer <token>`.

The authoritative endpoint list is in the generated OpenAPI schema; `docs/CONTRACT.md` lists the full contract used
during implementation. Summary:

| Group | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Diagnostic | `GET /diagnostic/questions`, `POST /diagnostic/submit`, `GET /diagnostic/latest` |
| Learning | `GET /learning/roadmap`, `GET /learning/next`, `GET /learning/lessons/{id}`, `POST /learning/lessons/{id}/complete` |
| Listening | `GET /listening/exercises`, `GET /listening/exercises/{id}`, `POST /listening/exercises/{id}/submit`, `GET/POST /listening/assets`, `GET /listening/assets/{id}/audio` |
| Reading | `GET /reading/exercises`, `GET /reading/exercises/{id}`, `POST /reading/exercises/{id}/submit` |
| Vocabulary | `GET /vocabulary`, `GET /vocabulary/topics`, `GET /vocabulary/review/due`, `GET /vocabulary/stats/summary`, `GET /vocabulary/{id}`, `POST /vocabulary/{id}/review` |
| Grammar | `GET /grammar/topics`, `GET /grammar/topics/{id}`, `POST /grammar/topics/{id}/submit` |
| Writing | `GET /writing/prompts`, `POST /writing/submissions`, `GET /writing/submissions`, `GET /writing/submissions/{id}` |
| Speaking | `GET /speaking/questions`, `GET /speaking/cue-cards`, `POST /speaking/sessions`, `GET /speaking/sessions`, `POST /speaking/sessions/{id}/followup` |
| Mistakes | `GET /mistakes`, `GET /mistakes/stats`, `POST /mistakes/{id}/resolve` |
| Exams | `GET /exams`, `POST /exams/{id}/start`, `GET /exams/sessions/{id}`, `PUT /exams/sessions/{id}/answers`, `POST /exams/sessions/{id}/submit`, `GET /exams/history` |
| Dashboard | `GET /dashboard`, `GET /dashboard/weekly` |
| Knowledge | `GET/POST /knowledge/documents`, `POST /knowledge/search`, `GET /knowledge/context`, `GET /knowledge/strategies`, `GET /knowledge/master-methods` |

## Example: register and submit a writing task

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"learner@example.com","password":"SecurePass123!"}' | python -c "import json,sys;print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://localhost:8000/api/v1/writing/submissions \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"prompt_id":"write_011","task_type":"task2","essay_text":"..."}'
```

### Question-type solving methods

`GET /knowledge/strategies` returns the full Vietnamese rule/method catalogue. Filters: `skill=reading|listening|writing|speaking`
and `type=` (or `question_type=`), for example `GET /knowledge/strategies?type=T%2FF%2FNG`. Each entry has
`rule_vi`, `steps_vi`, `traps_vi` and optional writing `variants`, plus a `disclaimer_vi`. Every Reading/Listening
question returned by the exercise endpoints includes the same `strategy` object, and graded `per_question` items
include it as well so a wrong answer immediately teaches the method for that type.

### Consolidated master method and evidence location

`GET /knowledge/master-methods` (optional `id=` filter) returns six Vietnamese guides from
`datasets/strategies/master_methods.json`: the universal loop, SKIM 60s, SCAN 20–30s, evidence
location (`P#-C#`), full-sentence completion and a quick-reference matrix. Every guide has
`rule_vi`, `steps_vi`, `traps_vi`, provenance, `verified: false` and a `disclaimer_vi`.

Reading/Listening exercise questions and graded `per_question` items also carry a `location`
object (`paragraph`, `sentence`, `line`, `text`, `label_vi`, `label_en`) pointing at the exact
sentence or transcript line that supports the answer. It is computed only from bundled text and
the question's own evidence/keywords; when no reliable match exists the field is omitted rather
than guessed.

## Response conventions

- Validation failures: `422 {"detail":"Validation failed","errors":[{"field":...,"message":...}]}`.
- Auth failures: `401`, conflicts: `409`, missing content: `404`.
- All AI feedback objects include `disclaimer` and `provider`. Estimated band ranges are two half-band values.
- Objective exercises expose answer keys **only after submission**, except grammar exercise explanations which are returned
  with the graded result.
- No endpoint returns an official IELTS score.

## Rate limits

`RATE_LIMIT_PER_MINUTE` (default 120) applies per client IP and path in a sliding 60-second window. It is process-local;
place a shared limiter in front of multiple workers.
