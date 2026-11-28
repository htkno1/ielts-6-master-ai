from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .api import (
    auth,
    dashboard,
    diagnostic,
    exams,
    grammar,
    knowledge,
    learning,
    listening,
    mistakes,
    reading,
    speaking,
    vocabulary,
    writing,
)
from .core.config import settings
from .core.errors import install_error_handlers
from .core.logging import configure_logging, logger
from .core.rate_limit import enforce_rate_limit
from .db.session import get_db, init_db
from .services.seed import seed_all

configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = next(get_db())
    try:
        counts = seed_all(db)
        logger.info("Seed complete: %s", counts)
    except Exception:
        logger.exception("Seed failed; application will still serve existing data")
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "IELTS learning platform. All AI band ranges are estimates, never official IELTS scores. "
        "Audio exercises require user-supplied, licensed audio."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    enforce_rate_limit(request)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "service": settings.app_name, "version": "1.0.0"}


for router in (
    auth.router,
    diagnostic.router,
    learning.router,
    listening.router,
    reading.router,
    vocabulary.router,
    grammar.router,
    writing.router,
    speaking.router,
    mistakes.router,
    exams.router,
    dashboard.router,
    knowledge.router,
):
    app.include_router(router, prefix=settings.api_prefix)

install_error_handlers(app)
