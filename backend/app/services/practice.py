from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ..db.models import Attempt, Mistake, uid
from .catalog import grade_questions, public_exercise

_FALLBACK_KEYWORDS = {
    "grammar": ("article", "tense", "agreement", "preposition", "relative", "grammar", "ngữ pháp", "mạo từ"),
    "vocabulary": ("word", "collocation", "synonym", "vocabulary", "từ vựng", "collocation"),
    "comprehension": ("meaning", "main idea", "inference", "evidence", "đọc hiểu", "ý chính"),
    "pronunciation": (" pronunciation", "ipa", "stress", "phonetic", "phát âm"),
    "logical": ("paragraph", "order", "cohesion", "logic", "đoạn văn", "mạch lạc"),
    "task_misunderstanding": ("question type", "instruction", "task", "đề bài", "yêu cầu"),
    "time_management": ("time", "minutes", "deadline", "thời gian"),
}


def classify(text: str, context: str = "") -> str:
    try:
        from ai_engine.adaptive import classify_mistake

        return classify_mistake(text, context)
    except Exception:
        combined = f"{text} {context}".casefold()
        for category, keywords in _FALLBACK_KEYWORDS.items():
            if any(keyword in combined for keyword in keywords):
                return category
        return "comprehension"


def record_mistakes(
    db: Session,
    user_id: str,
    mistakes: list[dict],
    *,
    skill: str,
    source: str,
) -> None:
    for item in mistakes[:50]:
        description = str(item.get("explanation") or item.get("prompt") or "Incorrect answer")[:2000]
        correction = str(item.get("answer") or "")[:500]
        existing = db.query(Mistake).filter(
            Mistake.user_id == user_id,
            Mistake.question_id == item.get("question_id"),
            Mistake.category == classify(description, skill),
            Mistake.resolved.is_(False),
        ).first()
        if existing:
            existing.occurrences += 1
            existing.description = description
            existing.correction = correction
            # Keep the most recent context so dashboards and adaptive logic see the
            # skill where the error recurred, not the first source that logged it.
            existing.skill = skill
            existing.source = source
        else:
            db.add(
                Mistake(
                    id=uid("mis"),
                    user_id=user_id,
                    skill=skill,
                    category=classify(description, skill),
                    source=source,
                    question_id=item.get("question_id"),
                    description=description,
                    correction=correction,
                    occurrences=1,
                    resolved=False,
                )
            )
    db.commit()


def create_attempt(
    db: Session,
    *,
    user_id: str,
    exercise_id: str,
    skill: str,
    mode: str,
    answers: dict,
    score: int,
    total: int,
    details: list,
    time_spent_seconds: int,
) -> dict:
    attempt = Attempt(
        id=uid("att"),
        user_id=user_id,
        exercise_id=exercise_id,
        skill=skill,
        mode=mode,
        answers=answers,
        score=score,
        total=total,
        details=details,
        time_spent_seconds=time_spent_seconds,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return {
        "attempt_id": attempt.id,
        "score": attempt.score,
        "total": attempt.total,
        "accuracy": round(attempt.score / attempt.total, 3) if attempt.total else 0.0,
        "created_at": attempt.created_at.isoformat(),
    }


def exercise_detail(exercise: dict, skill: str) -> dict:
    return public_exercise(exercise, skill)
