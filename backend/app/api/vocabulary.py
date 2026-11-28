from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.timeutil import naive_utc
from ..db.models import User, VocabularyItem, VocabularyReview
from ..db.session import get_db
from ..schemas.requests import ReviewRequest
from .deps import current_user

router = APIRouter(prefix="/vocabulary", tags=["vocabulary"])


def _public(item: VocabularyItem) -> dict:
    return item.public()


@router.get("/topics")
def topics(db: Session = Depends(get_db)) -> list[str]:
    rows = db.execute(select(VocabularyItem.ielts_topic).distinct()).scalars().all()
    return sorted(topic for topic in rows if topic)


@router.get("")
def list_items(
    topic: str | None = None,
    level: str | None = None,
    limit: int = 40,
    offset: int = 0,
    db: Session = Depends(get_db),
) -> list[dict]:
    limit = max(1, min(200, limit))
    offset = max(0, offset)
    stmt = select(VocabularyItem)
    if topic:
        stmt = stmt.where(VocabularyItem.ielts_topic == topic)
    if level:
        stmt = stmt.where(VocabularyItem.difficulty_level == level)
    stmt = stmt.order_by(VocabularyItem.id).limit(limit).offset(offset)
    return [_public(item) for item in db.scalars(stmt).all()]


@router.get("/review/due")
def due_reviews(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    now = naive_utc()
    stmt = (
        select(VocabularyItem, VocabularyReview)
        .join(VocabularyReview, VocabularyReview.vocab_id == VocabularyItem.id)
        .where(VocabularyReview.user_id == user.id, VocabularyReview.due_at <= now)
        .order_by(VocabularyReview.due_at)
        .limit(50)
    )
    return [
        {**_public(item), "rating": review.rating, "interval_days": review.interval_days, "due_at": review.due_at.isoformat()}
        for item, review in db.execute(stmt).all()
    ]


@router.get("/{item_id}")
def get_item(item_id: str, db: Session = Depends(get_db)) -> dict:
    item = db.get(VocabularyItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Vocabulary item not found")
    return _public(item)


@router.post("/{item_id}/review")
def review(
    item_id: str,
    payload: ReviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    item = db.get(VocabularyItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Vocabulary item not found")
    try:
        from ai_engine.adaptive import schedule_review

        result = schedule_review(current_interval=0, repetitions=0, rating=payload.rating)
    except Exception:
        interval = 1.0 if payload.rating < 3 else max(1.0, 2.0 ** max(0, payload.rating - 2))
        result = {
            "interval_days": interval,
            "repetitions": 0 if payload.rating < 3 else 1,
            "due_at": (datetime.now(timezone.utc) + timedelta(days=interval)).isoformat().replace("+00:00", "Z"),
        }
    review_row = db.scalar(
        select(VocabularyReview).where(VocabularyReview.user_id == user.id, VocabularyReview.vocab_id == item_id)
    )
    if review_row:
        try:
            from ai_engine.adaptive import schedule_review as schedule

            updated = schedule(
                current_interval=review_row.interval_days,
                repetitions=review_row.repetitions,
                rating=payload.rating,
            )
            result = updated
        except Exception:
            result["interval_days"] = max(1.0, review_row.interval_days * 2)
        review_row.rating = payload.rating
        review_row.interval_days = result["interval_days"]
        review_row.repetitions = result["repetitions"]
        review_row.due_at = datetime.fromisoformat(result["due_at"].replace("Z", "+00:00"))
    else:
        db.add(
            VocabularyReview(
                user_id=user.id,
                vocab_id=item_id,
                rating=payload.rating,
                interval_days=result["interval_days"],
                repetitions=result["repetitions"],
                due_at=datetime.fromisoformat(result["due_at"].replace("Z", "+00:00")),
            )
        )
    db.commit()
    return result


@router.get("/stats/summary")
def vocab_stats(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    total = db.scalar(select(func.count()).select_from(VocabularyItem)) or 0
    reviewed = db.scalar(
        select(func.count()).select_from(VocabularyReview).where(VocabularyReview.user_id == user.id)
    ) or 0
    due = db.scalar(
        select(func.count())
        .select_from(VocabularyReview)
        .where(VocabularyReview.user_id == user.id, VocabularyReview.due_at <= naive_utc())
    ) or 0
    return {"total_items": total, "reviewed_items": reviewed, "due_items": due}
