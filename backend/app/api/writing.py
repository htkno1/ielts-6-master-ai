from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import settings
from ..db.models import Assessment, User, WritingSubmission, uid
from ..db.session import get_db
from ..schemas.requests import WritingSubmit
from ..services.catalog import by_id, writing_prompts
from ..services.practice import classify, record_mistakes
from .deps import current_user

router = APIRouter(prefix="/writing", tags=["writing"])


@router.get("/prompts")
def list_prompts(task_type: str | None = None, format: str | None = None) -> list[dict]:
    result = []
    for prompt in writing_prompts():
        if task_type and prompt.get("task_type") != task_type:
            continue
        if format and prompt.get("format") != format:
            continue
        result.append(prompt)
    return result


@router.post("/submissions")
def submit(
    payload: WritingSubmit,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    prompt = by_id(writing_prompts(), payload.prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Writing prompt not found")
    from ai_engine.llm import get_llm_provider
    from ai_engine.assessment import assess_writing

    provider = get_llm_provider(
        settings.llm_provider, api_key=settings.openai_api_key, model=settings.openai_model, base_url=settings.openai_base_url
    )
    feedback = assess_writing(
        prompt=prompt.get("prompt", ""),
        task_type=payload.task_type,
        essay=payload.essay_text,
        provider=provider,
    )
    word_count = len(re.findall(r"[A-Za-zÀ-ỹ']+", payload.essay_text))
    submission = WritingSubmission(
        id=uid("wr"),
        user_id=user.id,
        prompt_id=payload.prompt_id,
        task_type=payload.task_type,
        essay_text=payload.essay_text,
        word_count=word_count,
        feedback=feedback,
    )
    db.add(submission)
    assessment = Assessment(
        id=uid("asm"),
        user_id=user.id,
        kind="writing",
        results=feedback,
        source="ai_estimate",
        disclaimer=feedback.get("disclaimer", ""),
    )
    db.add(assessment)
    db.commit()
    db.refresh(submission)
    mistakes = [
        {
            "question_id": issue.get("id") or issue.get("original", "")[:80],
            "explanation": issue.get("explanation_vi") or issue.get("suggestion", ""),
            "answer": issue.get("suggestion", ""),
        }
        for issue in feedback.get("issues", [])
    ]
    record_mistakes(db, user.id, mistakes, skill="writing", source="writing_feedback")
    return {"submission_id": submission.id, **feedback}


@router.get("/submissions")
def list_submissions(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    rows = db.scalars(
        select(WritingSubmission).where(WritingSubmission.user_id == user.id).order_by(WritingSubmission.created_at.desc())
    ).all()
    return [
        {
            "id": row.id,
            "prompt_id": row.prompt_id,
            "task_type": row.task_type,
            "word_count": row.word_count,
            "feedback": row.feedback,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.get("/submissions/{submission_id}")
def get_submission(submission_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    row = db.get(WritingSubmission, submission_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Submission not found")
    return {
        "id": row.id,
        "prompt_id": row.prompt_id,
        "task_type": row.task_type,
        "essay_text": row.essay_text,
        "word_count": row.word_count,
        "feedback": row.feedback,
        "created_at": row.created_at.isoformat(),
    }
