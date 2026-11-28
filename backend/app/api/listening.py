from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import PROJECT_ROOT
from ..db.models import AudioAsset, ListeningSession, User, uid
from ..db.session import get_db
from ..schemas.requests import AudioAssetCreate, SubmitRequest
from ..services.catalog import by_id, grade_questions, listening_exercises, public_exercise
from ..services.practice import create_attempt, record_mistakes
from .deps import current_user

router = APIRouter(prefix="/listening", tags=["listening"])


def _audio_status(exercise_id: str, db: Session) -> dict:
    asset = db.scalar(select(AudioAsset).where(AudioAsset.exercise_id == exercise_id))
    if asset and Path(asset.file_path).exists():
        return {"audio_status": "available", "audio_url": f"/api/v1/listening/assets/{exercise_id}/audio", "license": asset.license}
    return {"audio_status": "not_available", "audio_url": None, "license": None}


@router.get("/exercises")
def list_exercises(section: int | None = None, question_type: str | None = None) -> list[dict]:
    result = []
    for exercise in listening_exercises():
        if section is not None and exercise.get("section") != section:
            continue
        if question_type and not any(q.get("type") == question_type for q in exercise.get("questions", [])):
            continue
        item = public_exercise(exercise, "listening")
        item.pop("transcript", None)
        result.append(item)
    return result


@router.get("/exercises/{exercise_id}")
def get_exercise(exercise_id: str, db: Session = Depends(get_db)) -> dict:
    exercise = by_id(listening_exercises(), exercise_id)
    if not exercise:
        raise HTTPException(status_code=404, detail="Listening exercise not found")
    detail = public_exercise(exercise, "listening")
    detail.update(_audio_status(exercise_id, db))
    return detail


@router.post("/exercises/{exercise_id}/submit")
def submit(
    exercise_id: str,
    payload: SubmitRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    exercise = by_id(listening_exercises(), exercise_id)
    if not exercise:
        raise HTTPException(status_code=404, detail="Listening exercise not found")
    questions = exercise.get("questions", [])
    score, details, mistakes = grade_questions(questions, payload.answers, skill="listening", container=exercise)
    session = ListeningSession(
        id=uid("lsn"),
        user_id=user.id,
        exercise_id=exercise_id,
        mode=payload.mode,
        answers=payload.answers,
        score=score,
        total=len(questions),
        details=details,
    )
    db.add(session)
    attempt = create_attempt(
        db,
        user_id=user.id,
        exercise_id=exercise_id,
        skill="listening",
        mode=payload.mode,
        answers=payload.answers,
        score=score,
        total=len(questions),
        details=details,
        time_spent_seconds=payload.time_spent_seconds,
    )
    record_mistakes(db, user.id, mistakes, skill="listening", source="listening_practice")
    status = _audio_status(exercise_id, db)
    return {
        **attempt,
        "per_question": details,
        "mistakes": mistakes,
        "transcript": exercise.get("transcript", ""),
        "audio_status": status["audio_status"],
        "note_vi": "Transcript revealed after submission. Transcript study is not a substitute for real audio listening practice."
        if status["audio_status"] != "available"
        else "Transcript revealed after submission.",
    }


@router.get("/assets")
def list_assets(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "exercise_id": asset.exercise_id,
            "file_path": asset.file_path,
            "original_source": asset.original_source,
            "license": asset.license,
            "verified": asset.verified,
        }
        for asset in db.scalars(select(AudioAsset).order_by(AudioAsset.created_at)).all()
    ]


@router.post("/assets", status_code=201)
def register_asset(
    payload: AudioAssetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> dict:
    if not by_id(listening_exercises(), payload.exercise_id):
        raise HTTPException(status_code=404, detail="Listening exercise not found")
    path = Path(payload.file_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    resolved = path.resolve()
    root = PROJECT_ROOT.resolve()
    if root not in resolved.parents:
        raise HTTPException(status_code=400, detail="Audio file must be inside the project directory")
    if not resolved.is_file():
        raise HTTPException(status_code=409, detail="Audio file does not exist; no asset was registered")
    asset = db.scalar(select(AudioAsset).where(AudioAsset.exercise_id == payload.exercise_id))
    if asset:
        asset.file_path = str(resolved)
        asset.original_source = payload.original_source
        asset.license = payload.license
        asset.verified = True
    else:
        asset = AudioAsset(
            id=uid("aud"),
            exercise_id=payload.exercise_id,
            file_path=str(resolved),
            original_source=payload.original_source,
            license=payload.license,
            verified=True,
        )
        db.add(asset)
    db.commit()
    return {
        "exercise_id": asset.exercise_id,
        "file_path": str(resolved),
        "original_source": asset.original_source,
        "license": asset.license,
        "verified": asset.verified,
        "note_vi": "Đã đăng ký file audio do bạn cung cấp. Hệ thống không tạo hoặc sao chép audio bản quyền.",
    }


@router.get("/assets/{exercise_id}/audio")
def serve_audio(exercise_id: str, db: Session = Depends(get_db)) -> Response:
    asset = db.scalar(select(AudioAsset).where(AudioAsset.exercise_id == exercise_id))
    if not asset or not Path(asset.file_path).is_file():
        raise HTTPException(status_code=404, detail="No user-supplied audio is registered for this exercise")
    data = Path(asset.file_path).read_bytes()
    suffix = Path(asset.file_path).suffix.lower()
    media = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".ogg": "audio/ogg"}.get(suffix, "application/octet-stream")
    return Response(content=data, media_type=media, headers={"Cache-Control": "no-store"})
