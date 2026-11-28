from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import LearnerProfile, User, uid
from ..db.session import get_db
from ..schemas.requests import DiagnosticSubmit
from ..services.catalog import diagnostic_questions
from ..services.diagnostic import DISCLAIMER, build_diagnostic
from .deps import current_user

router = APIRouter(prefix="/diagnostic", tags=["diagnostic"])


@router.get("/questions")
def questions() -> dict:
    items = diagnostic_questions()
    order = ["listening", "reading", "writing", "speaking", "grammar", "vocabulary", "fluency", "pronunciation"]
    sections = []
    for skill in order:
        skill_items = [q for q in items if q.get("skill") == skill]
        if skill_items:
            sections.append(
                {
                    "key": skill,
                    "title": skill.title(),
                    "description": skill_items[0].get("note", "Answer all items you can; leave unknowns blank."),
                    "items": [
                        {k: q[k] for k in ("id", "skill", "type", "prompt", "options", "audio_status", "note") if k in q}
                        for q in skill_items
                    ],
                }
            )
    return {"disclaimer": DISCLAIMER, "sections": sections}


@router.post("/submit")
def submit(payload: DiagnosticSubmit, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    result = build_diagnostic([a.model_dump() for a in payload.answers], payload.writing_text, payload.speaking_transcript)
    estimates = result["estimates"]
    midpoints = [sum(v["estimated_range"]) / 2 for v in estimates.values() if v.get("estimated_range")]
    estimated_level = result["estimated_level"]
    profile = LearnerProfile(
        id=uid("prof"),
        user_id=user.id,
        source="diagnostic",
        estimated_level=estimated_level,
        estimates=estimates,
        strengths=result["strengths"],
        weaknesses=result["weaknesses"],
        error_patterns=result["error_patterns"],
        priorities=result["priorities"],
        schedule=result["schedule"],
        answers={a.item_id: a.value for a in payload.answers},
        disclaimer=result["disclaimer"],
        confidence=result["confidence"],
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return {
        "profile_id": profile.id,
        "estimates": estimates,
        "overall_estimated_range": result["overall_estimated_range"],
        "estimated_level": estimated_level,
        "confidence": result["confidence"],
        "strengths": result["strengths"],
        "weaknesses": result["weaknesses"],
        "error_patterns": result["error_patterns"],
        "priorities": result["priorities"],
        "schedule": result["schedule"],
        "disclaimer": result["disclaimer"],
        "midpoint_count": len(midpoints),
    }


@router.get("/latest")
def latest(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict | None:
    profile = db.scalar(
        select(LearnerProfile).where(LearnerProfile.user_id == user.id).order_by(LearnerProfile.created_at.desc())
    )
    return profile.public() if profile else None
