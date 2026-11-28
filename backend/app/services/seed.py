"""Idempotent seed loader for content catalogs and knowledge base."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import Course, Exam, GrammarTopic, KnowledgeChunk, KnowledgeDocument, Lesson, Module, VocabularyItem
from .catalog import exams, grammar_topics, roadmap, vocabulary


def seed_vocabulary(db: Session) -> int:
    added = 0
    for item in vocabulary():
        if not item.get("id") or not item.get("word"):
            continue
        existing = db.get(VocabularyItem, item["id"])
        if existing:
            continue
        db.add(
            VocabularyItem(
                id=item["id"],
                word=item["word"],
                ipa=item.get("ipa", ""),
                part_of_speech=item.get("part_of_speech", ""),
                vietnamese_meaning=item.get("vietnamese_meaning", ""),
                english_definition=item.get("english_definition", ""),
                example_sentence=item.get("example_sentence", ""),
                collocations=item.get("collocations", []),
                synonyms=item.get("synonyms", []),
                antonyms=item.get("antonyms", []),
                common_mistakes=item.get("common_mistakes", []),
                ielts_topic=item.get("ielts_topic", ""),
                difficulty_level=item.get("difficulty_level", "intermediate"),
            )
        )
        added += 1
    db.commit()
    return added


def seed_grammar(db: Session) -> int:
    added = 0
    for item in grammar_topics():
        if not item.get("id"):
            continue
        if db.get(GrammarTopic, item["id"]):
            continue
        db.add(
            GrammarTopic(
                id=item["id"],
                title=item.get("title", ""),
                topic=item.get("topic", ""),
                explanation_en=item.get("explanation_en", ""),
                explanation_vi=item.get("explanation_vi", ""),
                examples=item.get("examples", []),
                exercises=item.get("exercises", []),
                difficulty_level=item.get("difficulty_level", "intermediate"),
            )
        )
        added += 1
    db.commit()
    return added


def seed_roadmap(db: Session) -> int:
    added = 0
    course = db.scalar(select(Course).where(Course.title == "IELTS 6.0 Master AI"))
    if not course:
        course = Course(
            id="course_main",
            title="IELTS 6.0 Master AI",
            description="Adaptive IELTS preparation. Completion does not guarantee Band 6.0.",
            target_band=6.0,
        )
        db.add(course)
        db.commit()
    for stage in roadmap():
        module = db.scalar(select(Module).where(Module.course_id == course.id, Module.title == stage.get("title", "")))
        if not module:
            module = Module(
                id=f"mod_{stage.get('stage', 0)}",
                course_id=course.id,
                title=stage.get("title", f"Stage {stage.get('stage')}"),
                order_index=int(stage.get("stage", 0)),
            )
            db.add(module)
            db.commit()
            db.refresh(module)
        for lesson in stage.get("lessons", []):
            lid = lesson.get("id")
            if not lid or db.get(Lesson, lid):
                continue
            db.add(
                Lesson(
                    id=lid,
                    module_id=module.id,
                    title=lesson.get("title", ""),
                    description=lesson.get("description", ""),
                    skills=lesson.get("skills", []),
                    stage=int(stage.get("stage", 1)),
                    content={
                        "objectives": stage.get("objectives", []),
                        "assessment_criteria": stage.get("assessment_criteria", []),
                        "completion_requirements": stage.get("completion_requirements", []),
                        "estimated_hours": stage.get("estimated_hours"),
                    },
                )
            )
            added += 1
    db.commit()
    return added


def seed_exams(db: Session) -> int:
    added = 0
    for exam in exams():
        if not exam.get("id") or db.get(Exam, exam["id"]):
            continue
        db.add(
            Exam(
                id=exam["id"],
                title=exam.get("title", ""),
                format=exam.get("format", "academic"),
                duration_minutes=int(exam.get("duration_minutes", 120)),
                sections=exam.get("sections", []),
                notes_vi=exam.get("notes_vi", ""),
            )
        )
        added += 1
    db.commit()
    return added


def seed_knowledge(db: Session) -> int:
    try:
        from rag import chunk_document, embed, seed_documents
    except Exception:
        return 0
    added = 0
    for doc in seed_documents():
        if db.scalar(select(KnowledgeDocument).where(KnowledgeDocument.title == doc["title"])):
            continue
        record = KnowledgeDocument(
            id=f"doc_{len(doc['title']):0>4}_{added:03d}",
            title=doc["title"],
            source=doc["source"],
            content=doc["content"],
            meta=doc.get("metadata", {}),
        )
        db.add(record)
        db.flush()
        for chunk in chunk_document(doc["content"]):
            db.add(
                KnowledgeChunk(
                    id=f"chk_{added:03d}_{chunk['chunk_index']:03d}",
                    document_id=record.id,
                    chunk_index=chunk["chunk_index"],
                    text=chunk["text"],
                    embedding=embed(chunk["text"]),
                    meta=doc.get("metadata", {}),
                )
            )
        added += 1
    db.commit()
    return added


def seed_all(db: Session) -> dict[str, int]:
    return {
        "vocabulary": seed_vocabulary(db),
        "grammar": seed_grammar(db),
        "lessons": seed_roadmap(db),
        "exams": seed_exams(db),
        "knowledge_documents": seed_knowledge(db),
    }
