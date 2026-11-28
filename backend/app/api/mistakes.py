from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import Mistake, User
from ..db.session import get_db
from .deps import current_user

router = APIRouter(prefix="/mistakes", tags=["mistakes"])


@router.get("")
def list_mistakes(
    category: str | None = None,
    resolved: bool | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> list[dict]:
    stmt = select(Mistake).where(Mistake.user_id == user.id)
    if category:
        stmt = stmt.where(Mistake.category == category)
    if resolved is not None:
        stmt = stmt.where(Mistake.resolved.is_(resolved))
    stmt = stmt.order_by(Mistake.occurrences.desc(), Mistake.created_at.desc()).limit(200)
    return [row.public() for row in db.scalars(stmt).all()]


@router.get("/stats")
def stats(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    rows = db.query(Mistake).filter(Mistake.user_id == user.id).all()
    by_category: dict[str, int] = {}
    for row in rows:
        by_category[row.category] = by_category.get(row.category, 0) + row.occurrences
    return {
        "total_occurrences": sum(row.occurrences for row in rows),
        "open_items": sum(1 for row in rows if not row.resolved),
        "by_category": by_category,
    }


@router.post("/{mistake_id}/resolve")
def resolve(mistake_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    row = db.get(Mistake, mistake_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Mistake not found")
    row.resolved = True
    db.commit()
    return row.public()
