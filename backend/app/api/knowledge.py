from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db.models import KnowledgeChunk, KnowledgeDocument, User, uid
from ..db.session import get_db
from ..schemas.requests import KnowledgeDocumentCreate, KnowledgeSearch
from .deps import current_user

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def _chunks_for(db: Session) -> list[dict]:
    rows = db.query(KnowledgeChunk).all()
    return [
        {
            "text": row.text,
            "embedding": row.embedding,
            "chunk_index": row.chunk_index,
            "title": row.document.title,
            "source": row.document.source,
            "metadata": row.meta,
        }
        for row in rows
    ]


@router.post("/documents", status_code=201)
def ingest(payload: KnowledgeDocumentCreate, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    from rag import chunk_document, embed

    doc = KnowledgeDocument(
        id=uid("doc"),
        title=payload.title,
        source=payload.source or "user_upload",
        content=payload.content,
        meta={**payload.metadata, "uploaded_by": user.id},
    )
    db.add(doc)
    db.flush()
    for chunk in chunk_document(payload.content):
        db.add(
            KnowledgeChunk(
                id=uid("chk"),
                document_id=doc.id,
                chunk_index=chunk["chunk_index"],
                text=chunk["text"],
                embedding=embed(chunk["text"]),
                meta=doc.meta,
            )
        )
    db.commit()
    return {"id": doc.id, "title": doc.title, "source": doc.source, "chunks": len(doc.chunks)}


@router.get("/documents")
def list_documents(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "id": doc.id,
            "title": doc.title,
            "source": doc.source,
            "metadata": doc.meta,
            "chunks": len(doc.chunks),
            "created_at": doc.created_at.isoformat(),
        }
        for doc in db.query(KnowledgeDocument).order_by(KnowledgeDocument.created_at).all()
    ]


def _type_key(value: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


@router.get("/strategies")
def list_strategies(skill: str | None = None, type: str | None = None, question_type: str | None = None) -> list[dict]:
    """Rules and solving steps for every question type, in Vietnamese."""
    from ..services.catalog import question_strategies

    wanted = _type_key(type or question_type or "")
    result = []
    for entry in question_strategies():
        if skill and _type_key(entry.get("skill")) != _type_key(skill):
            continue
        if wanted:
            candidates = [entry.get("type", ""), *entry.get("aliases", [])]
            if not any(_type_key(candidate) == wanted for candidate in candidates):
                continue
        result.append(
            {
                **entry,
                "disclaimer_vi": "Đây là hướng dẫn luyện tập tự biên soạn, không phải quy định chính thức của IELTS và không thay thế giám khảo.",
            }
        )
    return result


@router.get("/master-methods")
def list_master_methods(id: str | None = None) -> list[dict]:
    """The consolidated skim / scan / locate / full-sentence method in Vietnamese."""
    from ..services.catalog import master_methods

    entries = master_methods()
    if id:
        entries = [entry for entry in entries if entry.get("id") == id]
    return [
        {
            **entry,
            "disclaimer_vi": "Đây là hướng dẫn luyện tập tự biên soạn, không phải quy định chính thức của IELTS và không đảm bảo điểm số.",
        }
        for entry in entries
    ]


@router.post("/search")
def search(payload: KnowledgeSearch, db: Session = Depends(get_db)) -> dict:
    from rag import build_context, format_sources, search_chunks

    results = search_chunks(_chunks_for(db), payload.query, top_k=payload.top_k, metadata_filter=payload.metadata_filter)
    return {
        "results": results,
        "context": build_context(results),
        "sources": format_sources(results),
        "note_vi": "Chỉ các đoạn có nguồn được trích dẫn mới được dùng làm ngữ cảnh; phần giải thích của AI được ghi nhận riêng.",
    }


@router.get("/context")
def context(query: str, db: Session = Depends(get_db)) -> dict:
    from rag import build_context, format_sources, search_chunks

    results = search_chunks(_chunks_for(db), query, top_k=4)
    return {"context": build_context(results), "sources": format_sources(results), "results": results}
