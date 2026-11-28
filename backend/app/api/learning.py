from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.timeutil import aware
from ..db.models import Attempt, LearnerProfile, Lesson, Mistake, ProgressRecord, User, VocabularyReview, uid
from ..db.session import get_db
from ..schemas.requests import LessonComplete
from ..services.catalog import roadmap
from .deps import current_user

router = APIRouter(prefix="/learning", tags=["learning"])


@router.get("/roadmap")
def get_roadmap() -> list[dict]:
    return roadmap()


@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: str, db: Session = Depends(get_db)) -> dict:
    lesson = db.get(Lesson, lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return {
        "id": lesson.id,
        "title": lesson.title,
        "description": lesson.description,
        "skills": lesson.skills,
        "stage": lesson.stage,
        "content": lesson.content,
    }


@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(
    lesson_id: str,
    payload: LessonComplete,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    if not db.get(Lesson, lesson_id):
        raise HTTPException(status_code=404, detail="Lesson not found")
    progress = ProgressRecord(
        id=uid("prg"),
        user_id=user.id,
        lesson_id=lesson_id,
        minutes_spent=payload.minutes_spent,
        completed=True,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(progress)
    db.commit()
    db.refresh(progress)
    return {"progress_id": progress.id, "completed_at": progress.completed_at.isoformat()}


@router.get("/next")
def next_lesson(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    profile = db.scalar(
        select(LearnerProfile).where(LearnerProfile.user_id == user.id).order_by(LearnerProfile.created_at.desc())
    )
    attempts = db.query(Attempt).filter(Attempt.user_id == user.id).order_by(Attempt.created_at.desc()).limit(30).all()
    mistakes = db.query(Mistake).filter(Mistake.user_id == user.id, Mistake.resolved.is_(False)).all()
    review_rows = db.query(VocabularyReview).filter(VocabularyReview.user_id == user.id).all()
    skill_rows = db.execute(
        select(Attempt.skill, Attempt.score, Attempt.total, Attempt.created_at).where(Attempt.user_id == user.id)
    ).all()
    payload = {
        "profile": profile.public() if profile else {},
        "attempts": [
            {
                "skill": a.skill,
                "accuracy": a.score / a.total if a.total else 0.0,
                "created_at": a.created_at.isoformat(),
                "exercise_id": a.exercise_id,
            }
            for a in attempts
        ],
        "mistakes": [m.public() for m in mistakes],
        "vocabulary": [
            {
                "vocab_id": r.vocab_id,
                "rating": r.rating,
                "interval_days": r.interval_days,
                "due_at": r.due_at.isoformat(),
                "overdue": aware(r.due_at) <= datetime.now(timezone.utc),
            }
            for r in review_rows
        ],
    }
    try:
        from ai_engine.adaptive import recommend_next

        recommendation = recommend_next(**payload)
    except Exception:
        skill_scores: dict[str, list[float]] = {}
        for row in skill_rows:
            skill_scores.setdefault(row[0], []).append(row[1] / row[2] if row[2] else 0.0)
        weakest = min(skill_scores, key=lambda s: sum(skill_scores[s]) / len(skill_scores[s])) if skill_scores else "reading"
        lesson_ids = [lesson.get("id") for stage in roadmap() for lesson in stage.get("lessons", [])]
        recommendation = {
            "skill": weakest,
            "lesson_id": lesson_ids[0] if lesson_ids else "lesson_001",
            "exercise_id": "read_001" if weakest == "reading" else "listen_001",
            "difficulty": "foundation",
            "reasons": ["Chưa có đủ dữ liệu; hệ thống bắt đầu với kỹ năng cần cải thiện nhất."],
            "vocabulary": [],
            "grammar_revision": [],
            "daily_targets": ["Hoàn thành 1 bài ngắn", "Ôn 10 từ vựng", "Ghi lại 3 lỗi sai"],
        }
    return {
        **recommendation,
        "disclaimer_vi": "Gợi ý học tập được tạo bởi thuật toán, không phải phán đoán trình độ chính thức.",
    }
