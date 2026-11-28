"""SM-2-lite spaced-repetition scheduling."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def schedule_review(
    *, current_interval: int, repetitions: int, rating: int
) -> dict[str, object]:
    """Compute the next review for a 0-5 recall rating.

    ``rating < 3`` means recall failed: repetitions reset to 0 and the item is
    reviewed again tomorrow. Otherwise the interval grows 1 -> 6 days and then
    by an ease factor derived from the rating (1.3, 1.45 or 1.6).
    """
    try:
        quality = max(0, min(5, int(rating)))
    except (TypeError, ValueError):
        quality = 0
    try:
        interval = max(0, int(current_interval))
    except (TypeError, ValueError):
        interval = 0
    try:
        reps = max(0, int(repetitions))
    except (TypeError, ValueError):
        reps = 0

    if quality < 3:
        next_interval, next_reps = 1, 0
    elif reps == 0:
        next_interval, next_reps = 1, 1
    elif reps == 1:
        next_interval, next_reps = 6, 2
    else:
        ease = 1.3 + (quality - 3) * 0.15
        next_interval = max(1, round(max(interval, 1) * ease))
        next_reps = reps + 1

    due = datetime.now(timezone.utc) + timedelta(days=next_interval)
    return {
        "interval_days": next_interval,
        "repetitions": next_reps,
        "due_at": due.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
