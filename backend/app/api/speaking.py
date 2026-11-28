from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import PROJECT_ROOT, settings
from ..db.models import Assessment, SpeakingSession, User, uid
from ..db.session import get_db
from ..schemas.requests import SpeakingSubmit
from ..services.catalog import by_id, cue_cards, speaking_questions
from .deps import current_user

router = APIRouter(prefix="/speaking", tags=["speaking"])


@router.get("/questions")
def questions(part: int | None = None) -> list[dict]:
    items = speaking_questions()
    if part is not None:
        items = [item for item in items if item.get("part") == part]
    return [
        {k: q[k] for k in ("id", "part", "topic", "question", "vocabulary_hints") if k in q}
        for q in items
    ]


@router.get("/cue-cards")
def get_cue_cards() -> list[dict]:
    return cue_cards()


@router.post("/sessions")
def create_session(
    payload: SpeakingSubmit,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    question = by_id(speaking_questions(), payload.question_id or "")
    question_text = question.get("question") if question else "Describe a topic you know well."
    transcript = (payload.transcript or "").strip()
    if payload.audio_filename:
        candidate = Path(payload.audio_filename)
        if not candidate.is_absolute():
            candidate = PROJECT_ROOT / "backend" / "uploads" / candidate.name
        audio_path = str(candidate.resolve()) if candidate.exists() else None
        stt_status = "user_supplied_transcript" if transcript else "not_performed_no_stt_evidence"
    else:
        audio_path = None
        stt_status = "typed_transcript" if transcript else "no_response"

    words = re.findall(r"[A-Za-zÀ-ỹ']+", transcript)
    fillers = {
        filler: len(re.findall(rf"\b{filler}\b", transcript, flags=re.I))
        for filler in ("um", "uh", "like", "you know", "basically")
    }
    wpm = round(len(words) / (payload.duration_seconds / 60), 1) if payload.duration_seconds else 0.0
    metrics = {
        "word_count": len(words),
        "speaking_seconds": payload.duration_seconds,
        "words_per_minute": wpm,
        "filler_counts": fillers,
        "filler_total": sum(fillers.values()),
        "lexical_diversity": round(len({w.casefold() for w in words}) / max(1, len(words)), 3),
        "audio_recorded": audio_path is not None,
    }

    from ai_engine.llm import get_llm_provider
    from ai_engine.assessment import assess_speaking

    provider = get_llm_provider(
        settings.llm_provider, api_key=settings.openai_api_key, model=settings.openai_model, base_url=settings.openai_base_url
    )
    feedback = assess_speaking(
        part=payload.part,
        question=question_text,
        transcript=transcript,
        filler_counts=fillers,
        words_per_minute=wpm,
        provider=provider,
    )
    session = SpeakingSession(
        id=uid("spk"),
        user_id=user.id,
        part=payload.part,
        question_id=payload.question_id,
        audio_path=audio_path,
        transcript=transcript,
        stt_status=stt_status,
        metrics=metrics,
        feedback=feedback,
    )
    db.add(session)
    db.add(
        Assessment(
            id=uid("asm"),
            user_id=user.id,
            kind="speaking",
            results=feedback,
            source="ai_estimate",
            disclaimer=feedback.get("disclaimer", ""),
        )
    )
    db.commit()
    db.refresh(session)
    return {"session_id": session.id, "stt_status": stt_status, "metrics": metrics, **feedback}


@router.get("/sessions")
def list_sessions(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    rows = db.scalars(
        select(SpeakingSession).where(SpeakingSession.user_id == user.id).order_by(SpeakingSession.created_at.desc())
    ).all()
    return [
        {
            "id": row.id,
            "part": row.part,
            "question_id": row.question_id,
            "transcript": row.transcript,
            "stt_status": row.stt_status,
            "metrics": row.metrics,
            "feedback": row.feedback,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.post("/sessions/{session_id}/followup")
def followup(session_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    session = db.get(SpeakingSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Speaking session not found")
    candidates = [q for q in speaking_questions() if q.get("part") == session.part and q.get("id") != session.question_id]
    if not candidates:
        candidates = speaking_questions()
    if not candidates:
        return {"question": "Can you give an example from your own experience?"}
    index = hash(session.id) % len(candidates)
    chosen = candidates[index]
    return {
        "question": chosen.get("question"),
        "question_id": chosen.get("id"),
        "note_vi": "Câu hỏi tiếp theo được hỏi sau khi bạn đã trả lời; đáp án gợi ý không bao giờ được tiết lộ trước.",
    }
