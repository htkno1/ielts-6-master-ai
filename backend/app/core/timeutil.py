from __future__ import annotations

from datetime import datetime, timezone


def aware(value: datetime) -> datetime:
    """SQLite returns timezone-naive datetimes; normalize before arithmetic."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def naive_utc() -> datetime:
    """Naive UTC for database filtering (SQLite stores timestamps without offsets)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
