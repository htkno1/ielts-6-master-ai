from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from ..core.timeutil import aware
from ..db.models import Attempt, Exam, ExamSession, User, uid
from ..db.session import get_db
from ..schemas.requests import AnswerUpdate, ExamStart
from ..services.catalog import (
    by_id,
    grade_questions,
    listening_exercises,
    public_question,
    reading_exercises,
    speaking_questions,
    writing_prompts,
)
from ..services.practice import record_mistakes
from .deps import current_user

router = APIRouter(prefix="/exams", tags=["exams"])


def _find_question(section: dict, qid: str) -> dict | None:
    for exercise_id in section.get("source_exercise_ids", []):
        for source in (reading_exercises(), listening_exercises()):
            exercise = by_id(source, exercise_id)
            if exercise:
                question = by_id(exercise.get("questions", []), qid)
                if question:
                    return question
    return None


def _exam_questions(exam: Exam) -> list[dict]:
    """Expand source exercises and include manual-review prompts."""
    result: list[dict] = []
    seen: set[str] = set()
    for section in exam.sections or []:
        section_name = section.get("name")
        for qid in section.get("question_ids", []):
            question = _find_question(section, qid)
            if question:
                item = dict(question)
                item["section"] = section_name
                result.append(item)
                seen.add(str(item.get("id")))
            else:
                # Writing/Speaking prompts have no objective answer key.
                prompt = (
                    by_id(writing_prompts(), qid)
                    or by_id(speaking_questions(), qid)
                )
                if prompt:
                    result.append(
                        {
                            "id": qid,
                            "type": "writing_prompt" if str(qid).startswith("write") else "speaking_prompt",
                            "prompt": prompt.get("prompt") or prompt.get("question", ""),
                            "section": section_name,
                            "manual_review": True,
                            "answer": None,
                            "options": [],
                        }
                    )
                    seen.add(qid)
        if section.get("question_ids"):
            continue
        for exercise_id in section.get("source_exercise_ids", []):
            for source in (reading_exercises(), listening_exercises()):
                exercise = by_id(source, exercise_id)
                if not exercise:
                    continue
                for question in exercise.get("questions", []):
                    qid = str(question.get("id"))
                    if qid in seen:
                        continue
                    item = dict(question)
                    item["section"] = section_name
                    result.append(item)
                    seen.add(qid)
    return result


@router.get("")
def list_exams(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "id": exam.id,
            "title": exam.title,
            "format": exam.format,
            "duration_minutes": exam.duration_minutes,
            "sections": exam.sections,
            "notes_vi": exam.notes_vi,
            "disclaimer": "Unofficial practice simulation. Not an authentic IELTS paper and not an official score.",
        }
        for exam in db.query(Exam).order_by(Exam.id).all()
    ]


@router.post("/{exam_id}/start")
def start(exam_id: str, payload: ExamStart, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    now = datetime.now(timezone.utc)
    session = ExamSession(
        id=uid("exs"),
        user_id=user.id,
        exam_id=exam_id,
        mode=payload.mode,
        answers={},
        started_at=now,
        ends_at=now + timedelta(minutes=exam.duration_minutes),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "session_id": session.id,
        "exam_id": exam_id,
        "started_at": session.started_at.isoformat(),
        "ends_at": session.ends_at.isoformat(),
        "duration_minutes": exam.duration_minutes,
        "questions": [public_question(q) | {"section": q.get("section")} for q in _exam_questions(exam)],
        "sections": exam.sections,
        "notes_vi": exam.notes_vi,
    }


@router.get("/sessions/{session_id}")
def get_session(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = db.get(ExamSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Exam session not found")
    now = datetime.now(timezone.utc)
    return {
        "session_id": session.id,
        "exam_id": session.exam_id,
        "answers": session.answers,
        "started_at": session.started_at.isoformat(),
        "ends_at": session.ends_at.isoformat(),
        "seconds_remaining": max(0, int((aware(session.ends_at) - now).total_seconds())),
        "submitted_at": session.submitted_at.isoformat() if session.submitted_at else None,
        "results": session.results,
    }


@router.put("/sessions/{session_id}/answers")
def save_answers(
    session_id: str,
    payload: AnswerUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    session = db.get(ExamSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Exam session not found")
    if session.submitted_at or datetime.now(timezone.utc) >= aware(session.ends_at):
        raise HTTPException(status_code=409, detail="Exam session is closed")
    session.answers.update(payload.answers)
    flag_modified(session, "answers")
    db.commit()
    return {"saved": len(payload.answers), "answers": session.answers}


@router.post("/sessions/{session_id}/submit")
def submit(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = db.get(ExamSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Exam session not found")
    if session.submitted_at:
        raise HTTPException(status_code=409, detail="Exam session already submitted")
    exam = db.get(Exam, session.exam_id)
    assert exam is not None
    questions = _exam_questions(exam)
    gradeable = [q for q in questions if q.get("answer") is not None]
    manual = [q for q in questions if q.get("answer") is None]
    score, details, mistakes = grade_questions(gradeable, session.answers)
    now = datetime.now(timezone.utc)
    late = now > aware(session.ends_at)
    session.submitted_at = now
    session.results = {
        "score": score,
        "total": len(gradeable),
        "accuracy": round(score / len(gradeable), 3) if gradeable else 0.0,
        "submitted_after_deadline": late,
        "per_question": details,
        "manual_review_items": [{"id": q.get("id"), "section": q.get("section")} for q in manual],
        "manual_review_sections": [
            s.get("name") for s in (exam.sections or []) if "writing" in str(s.get("name", "")).lower() or "speaking" in str(s.get("name", "")).lower()
        ],
        "disclaimer": "Unofficial practice simulation; results are not official IELTS scores.",
    }
    db.add(
        Attempt(
            id=uid("att"),
            user_id=user.id,
            exercise_id=exam.id,
            skill="mixed",
            mode="exam",
            answers=session.answers,
            score=score,
            total=len(gradeable),
            details=details,
            time_spent_seconds=int((now - aware(session.started_at)).total_seconds()),
        )
    )
    record_mistakes(db, user.id, mistakes, skill="mixed", source="mock_exam")
    db.commit()
    return session.results


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    rows = db.query(ExamSession).filter(ExamSession.user_id == user.id).order_by(ExamSession.created_at.desc()).all()
    return [
        {
            "session_id": row.id,
            "exam_id": row.exam_id,
            "started_at": row.started_at.isoformat(),
            "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
            "score": row.results.get("score") if row.results else None,
            "total": row.results.get("total") if row.results else None,
        }
        for row in rows
    ]
