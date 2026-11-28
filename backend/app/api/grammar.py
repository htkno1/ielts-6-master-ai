from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db.models import GrammarTopic
from ..db.session import get_db
from ..schemas.requests import GrammarSubmit
from ..services.catalog import normalize_text, normalized_answer

router = APIRouter(prefix="/grammar", tags=["grammar"])


def _public(topic: GrammarTopic) -> dict:
    return {
        "id": topic.id,
        "title": topic.title,
        "topic": topic.topic,
        "explanation_en": topic.explanation_en,
        "explanation_vi": topic.explanation_vi,
        "examples": topic.examples,
        "difficulty_level": topic.difficulty_level,
        "exercises": [
            {k: ex.get(k) for k in ("id", "type", "prompt", "options") if k in ex}
            for ex in topic.exercises
        ],
    }


@router.get("/topics")
def list_topics(db: Session = Depends(get_db)) -> list[dict]:
    topics = db.query(GrammarTopic).order_by(GrammarTopic.id).all()
    return [_public(topic) for topic in topics]


@router.get("/topics/{topic_id}")
def get_topic(topic_id: str, db: Session = Depends(get_db)) -> dict:
    topic = db.get(GrammarTopic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Grammar topic not found")
    return _public(topic)


@router.post("/topics/{topic_id}/submit")
def submit(topic_id: str, payload: GrammarSubmit, db: Session = Depends(get_db)) -> dict:
    topic = db.get(GrammarTopic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Grammar topic not found")
    score = 0
    explanations = []
    exercises = topic.exercises or []
    for exercise in exercises:
        eid = str(exercise.get("id", ""))
        given = payload.answers.get(eid)
        expected = exercise.get("answer")
        correct = given is not None and normalize_text(expected) == normalized_answer(given, exercise.get("options", []))
        if correct:
            score += 1
        explanations.append(
            {
                "id": eid,
                "correct": correct,
                "answer": expected,
                "given": given,
                "explanation_vi": exercise.get("explanation_vi", ""),
            }
        )
    return {
        "score": score,
        "total": len(exercises),
        "accuracy": round(score / len(exercises), 3) if exercises else 0.0,
        "explanations": explanations,
        "note_vi": "Ngữ pháp được giải thích bằng tiếng Việt ở level foundation/intermediate.",
    }
