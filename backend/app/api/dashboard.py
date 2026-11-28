from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.timeutil import aware
from ..db.models import Attempt, LearnerProfile, Mistake, ProgressRecord, User, VocabularyReview
from ..db.session import get_db
from .deps import current_user

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _streak(dates: list[datetime]) -> int:
    unique = {d.date() for d in dates}
    if not unique:
        return 0
    today = datetime.now(timezone.utc).date()
    cursor = today if today in unique else today - timedelta(days=1)
    streak = 0
    while cursor in unique:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _skill_accuracy(attempts: list[Attempt]) -> dict[str, dict]:
    grouped: dict[str, list[Attempt]] = defaultdict(list)
    for attempt in attempts:
        grouped[attempt.skill].append(attempt)
    result = {}
    for skill, rows in grouped.items():
        recent = rows[-10:]
        total = sum(row.total for row in recent)
        score = sum(row.score for row in recent)
        result[skill] = {
            "verified_practice_accuracy": round(score / total, 3) if total else 0.0,
            "attempts": len(recent),
            "label": "verified practice result (not an IELTS score)",
        }
    return result


@router.get("")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    profile = db.scalar(
        select(LearnerProfile).where(LearnerProfile.user_id == user.id).order_by(LearnerProfile.created_at.desc())
    )
    attempts = db.query(Attempt).filter(Attempt.user_id == user.id).order_by(Attempt.created_at).all()
    progress = db.query(ProgressRecord).filter(ProgressRecord.user_id == user.id).all()
    mistakes = db.query(Mistake).filter(Mistake.user_id == user.id).all()
    reviews = db.query(VocabularyReview).filter(VocabularyReview.user_id == user.id).all()
    activity_dates = [a.created_at for a in attempts] + [p.completed_at for p in progress]
    estimates = profile.estimates if profile else {}
    estimated_bands = {
        skill: data.get("estimated_range")
        for skill, data in estimates.items()
        if isinstance(data, dict) and data.get("estimated_range")
    }
    return {
        "overall_estimated_band": profile.estimates.get("overall") if profile else None,
        "overall_estimated_range": [round(min(r[0] for r in estimated_bands.values()), 1), round(max(r[1] for r in estimated_bands.values()), 1)] if estimated_bands else None,
        "estimated_level": profile.estimated_level if profile else "unestimated",
        "score_labels": {
            "estimated": "AI estimate — not an official IELTS score",
            "verified": "Verified practice result — still not an IELTS score",
        },
        "skill_estimates": estimated_bands,
        "skill_practice": _skill_accuracy(attempts),
        "study_streak_days": _streak(activity_dates),
        "learning_hours": round(sum(p.minutes_spent for p in progress) / 60, 2),
        "lessons_completed": len(progress),
        "vocabulary": {
            "reviews": len(reviews),
            "due": sum(1 for r in reviews if aware(r.due_at) <= datetime.now(timezone.utc)),
            "average_interval_days": round(sum(r.interval_days for r in reviews) / len(reviews), 2) if reviews else 0,
        },
        "grammar": {"topics_practiced": len({a.exercise_id for a in attempts if a.skill == "grammar"})},
        "mistakes": {
            "open": sum(1 for m in mistakes if not m.resolved),
            "total_occurrences": sum(m.occurrences for m in mistakes),
            "by_category": _category_counts(mistakes),
        },
        "target_band": 6.0,
        "target_progress_percent": _target_progress(estimated_bands),
        "disclaimer": "AI estimates are not official IELTS scores. Practice accuracy is not equivalent to an exam band.",
    }


def _category_counts(mistakes: list[Mistake]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for mistake in mistakes:
        counts[mistake.category] += mistake.occurrences
    return dict(counts)


def _target_progress(estimates: dict) -> float:
    if not estimates:
        return 0.0
    mids = [(r[0] + r[1]) / 2 for r in estimates.values()]
    return round(max(0.0, min(100.0, (sum(mids) / len(mids)) / 6.0 * 100)), 1)


@router.get("/weekly")
def weekly(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    attempts = db.query(Attempt).filter(Attempt.user_id == user.id).order_by(Attempt.created_at).all()
    today = datetime.now(timezone.utc).date()
    result = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        rows = [a for a in attempts if a.created_at.date() == day]
        total = sum(a.total for a in rows)
        score = sum(a.score for a in rows)
        result.append(
            {
                "date": day.isoformat(),
                "accuracy": round(score / total, 3) if total else None,
                "attempts": len(rows),
                "label": "verified practice",
            }
        )
    return result
