# Deployment

## Production checklist

1. Copy `.env.example` to `.env` on the host and set **strong** `SECRET_KEY` and `POSTGRES_PASSWORD`.
2. Set `ENVIRONMENT=production`, restrict `CORS_ORIGINS` to your frontend domain and lower `RATE_LIMIT_PER_MINUTE` if needed.
3. Provide `OPENAI_API_KEY` only if you accept external processing of learner text; otherwise the deterministic mock is used.
   Never place the key in frontend code or commit `.env`.
4. Build and start with `docker compose up --build -d`. The backend container runs `alembic upgrade head` first.
5. Terminate TLS at a reverse proxy (Caddy/Nginx/load balancer) and forward to ports 8000/3000.
6. Configure encrypted nightly PostgreSQL backups as described in `database/README.md` and rehearse restores.
7. Restrict access to uploaded audio and database volumes; do not expose them directly.
8. Monitor structured JSON logs (`level`, `logger`, `message`, `path`) and alert on repeated 500s.

## Scaling notes

- The rate limiter is in-memory and per process. Behind multiple workers, replace `core/rate_limit.py` with a Redis-backed
  sliding window and keep the same `enforce_rate_limit(request)` interface.
- `sqlite` is for local development only. Production uses PostgreSQL through `DATABASE_URL`.
- The RAG vector search scans chunks in Python on each query. It is intentionally simple and sufficient for the bundled
  knowledge base. For large user document collections, move embeddings to pgvector and apply metadata filters in SQL;
  keep `rag` interfaces unchanged.
- Audio files are served from the project directory by the API. For production, use object storage with signed URLs and
  register the resulting URL through the audio asset flow after validating ownership/licence.

## Known limitations in production

- No asynchronous worker queue: LLM calls happen inside request handling. Use a queue for high concurrency.
- No STT/TTS service is configured by default. Audio recording is stored locally and learners supply transcripts.
- Pronunciation scoring requires an acoustic analysis provider that is not bundled; the API states this openly.
- The application deliberately issues no official IELTS band scores.

## Health check

`GET /health` returns `{"status":"ok", ...}`. Use it for container and load-balancer probes.
