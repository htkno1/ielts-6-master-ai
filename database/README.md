# Database operations

## Schema

SQLAlchemy models live in `backend/app/db/models.py`. The initial Alembic migration is in
`backend/alembic/versions/`. Apply migrations from `backend/`:

```bash
alembic upgrade head
alembic downgrade -1
alembic revision --autogenerate -m "describe change"
```

`docker-compose.yml` runs `alembic upgrade head` before starting the API. The API also calls
`Base.metadata.create_all()` at startup for a zero-configuration local run; in production use
migrations as the source of truth.

## Seed data

```bash
PYTHONPATH=.:backend python -m database.seed
```

Seeding is idempotent and loads vocabulary, grammar, roadmap lessons, mock exams and the RAG
knowledge base. Seeded band information is descriptive, never an official score.

## Backup guidance (PostgreSQL)

Create a nightly backup outside the container:

```bash
docker compose exec -T postgres pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
  | gzip > "database/backups/ielts-$(date +%F).sql.gz"
```

Restore into a fresh database:

```bash
gunzip -c database/backups/ielts-YYYY-MM-DD.sql.gz \
  | docker compose exec -T postgres psql -U "$POSTGRES_USER" "$POSTGRES_DB"
```

Keep backups encrypted at rest, restrict filesystem permissions, and test restores periodically.
Never store API keys or user passwords in backups; password hashes only.

## Privacy

- User email and learning records are personal data. Delete an account by deleting its `users`
  row; FK `ON DELETE CASCADE` removes related records.
- Do not commit `.env`, database files, or uploaded audio.
- Access logs are structured JSON and do not log request bodies or secrets.
