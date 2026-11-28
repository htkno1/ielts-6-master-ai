from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db.models import User
from ..db.session import get_db
from ..schemas.requests import SubmitRequest
from ..services.catalog import by_id, grade_questions, public_exercise, reading_exercises
from ..services.practice import create_attempt, record_mistakes
from .deps import current_user

router = APIRouter(prefix="/reading", tags=["reading"])


@router.get("/exercises")
def list_exercises(format: str | None = None, question_type: str | None = None) -> list[dict]:
    result = []
    for exercise in reading_exercises():
        if format and exercise.get("format") != format:
            continue
        if question_type and not any(q.get("type") == question_type for q in exercise.get("questions", [])):
            continue
        result.append(public_exercise(exercise, "reading"))
    return result


@router.get("/exercises/{exercise_id}")
def get_exercise(exercise_id: str) -> dict:
    exercise = by_id(reading_exercises(), exercise_id)
    if not exercise:
        raise HTTPException(status_code=404, detail="Reading exercise not found")
    return public_exercise(exercise, "reading")


@router.post("/exercises/{exercise_id}/submit")
def submit(
    exercise_id: str,
    payload: SubmitRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    exercise = by_id(reading_exercises(), exercise_id)
    if not exercise:
        raise HTTPException(status_code=404, detail="Reading exercise not found")
    questions = exercise.get("questions", [])
    score, details, mistakes = grade_questions(questions, payload.answers, skill="reading", container=exercise)
    attempt = create_attempt(
        db,
        user_id=user.id,
        exercise_id=exercise_id,
        skill="reading",
        mode=payload.mode,
        answers=payload.answers,
        score=score,
        total=len(questions),
        details=details,
        time_spent_seconds=payload.time_spent_seconds,
    )
    record_mistakes(db, user.id, mistakes, skill="reading", source="reading_practice")
    return {
        **attempt,
        "per_question": details,
        "mistakes": mistakes,
        "vocabulary": exercise.get("vocabulary", []),
        "paraphrase_analysis": exercise.get("paraphrase_analysis", []),
        "strategy_note_vi": "Đọc lướt để tìm ý chính, đọc kỹ để tìm bằng chứng; đối chiếu paraphrase thay vì tìm từ giống hệt.",
    }
