"""SQLAlchemy models.

Portable across SQLite (local/test) and PostgreSQL (production) via DATABASE_URL.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def uid(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow, nullable=False)


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (Index("ix_users_email", "email", unique=True),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("usr"))
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(160))
    native_language: Mapped[str | None] = mapped_column(String(60))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    profiles: Mapped[list["LearnerProfile"]] = relationship(back_populates="user", cascade="all, delete-orphan")

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "native_language": self.native_language,
            "created_at": self.created_at.isoformat(),
        }


class LearnerProfile(TimestampMixin, Base):
    __tablename__ = "learner_profiles"
    __table_args__ = (Index("ix_profile_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("prof"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    source: Mapped[str] = mapped_column(String(40), default="diagnostic")
    estimated_level: Mapped[str] = mapped_column(String(40), default="unestimated")
    estimates: Mapped[dict] = mapped_column(JSON, default=dict)
    strengths: Mapped[list] = mapped_column(JSON, default=list)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list)
    error_patterns: Mapped[list] = mapped_column(JSON, default=list)
    priorities: Mapped[list] = mapped_column(JSON, default=list)
    schedule: Mapped[list] = mapped_column(JSON, default=list)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    disclaimer: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[str] = mapped_column(String(20), default="low")

    user: Mapped[User] = relationship(back_populates="profiles")

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "estimated_level": self.estimated_level,
            "estimates": self.estimates,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "error_patterns": self.error_patterns,
            "priorities": self.priorities,
            "schedule": self.schedule,
            "confidence": self.confidence,
            "disclaimer": self.disclaimer,
            "created_at": self.created_at.isoformat(),
        }


class Course(TimestampMixin, Base):
    __tablename__ = "courses"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("course"))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    target_band: Mapped[float] = mapped_column(Float, default=6.0)
    stage_order: Mapped[int] = mapped_column(Integer, default=0)


class Module(TimestampMixin, Base):
    __tablename__ = "modules"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("mod"))
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)


class Lesson(TimestampMixin, Base):
    __tablename__ = "lessons"
    __table_args__ = (Index("ix_lessons_stage", "stage"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, nullable=False)
    module_id: Mapped[str | None] = mapped_column(ForeignKey("modules.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[list] = mapped_column(JSON, default=list)
    stage: Mapped[int] = mapped_column(Integer, default=1)
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    order_index: Mapped[int] = mapped_column(Integer, default=0)


class Exercise(TimestampMixin, Base):
    __tablename__ = "exercises"
    __table_args__ = (Index("ix_exercises_skill_type", "skill", "exercise_type"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, nullable=False)
    lesson_id: Mapped[str | None] = mapped_column(ForeignKey("lessons.id", ondelete="SET NULL"))
    skill: Mapped[str] = mapped_column(String(40), nullable=False)
    exercise_type: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    dataset_id: Mapped[str | None] = mapped_column(String(60))
    difficulty: Mapped[str] = mapped_column(String(20), default="intermediate")


class Question(TimestampMixin, Base):
    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, nullable=False)
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(60), nullable=False)
    options: Mapped[list] = mapped_column(JSON, default=list)
    answer_text: Mapped[str | None] = mapped_column(Text)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)


class Answer(TimestampMixin, Base):
    __tablename__ = "answers"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("ans"))
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    label: Mapped[str] = mapped_column(String(10), nullable=False)
    text_value: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)


class Attempt(TimestampMixin, Base):
    __tablename__ = "attempts"
    __table_args__ = (Index("ix_attempts_user_skill", "user_id", "skill", "created_at"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("att"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    exercise_id: Mapped[str] = mapped_column(String(60), nullable=False)
    skill: Mapped[str] = mapped_column(String(40), nullable=False)
    mode: Mapped[str] = mapped_column(String(20), default="practice")
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    details: Mapped[list] = mapped_column(JSON, default=list)
    time_spent_seconds: Mapped[int] = mapped_column(Integer, default=0)


class Assessment(TimestampMixin, Base):
    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("asm"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    results: Mapped[dict] = mapped_column(JSON, default=dict)
    source: Mapped[str] = mapped_column(String(50), default="ai_estimate")
    disclaimer: Mapped[str] = mapped_column(Text, default="")


class WritingSubmission(TimestampMixin, Base):
    __tablename__ = "writing_submissions"
    __table_args__ = (Index("ix_writing_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("wr"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    prompt_id: Mapped[str] = mapped_column(String(60), nullable=False)
    task_type: Mapped[str] = mapped_column(String(40), nullable=False)
    essay_text: Mapped[str] = mapped_column(Text, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, default=0)
    feedback: Mapped[dict] = mapped_column(JSON, default=dict)


class SpeakingSession(TimestampMixin, Base):
    __tablename__ = "speaking_sessions"
    __table_args__ = (Index("ix_speaking_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("spk"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    part: Mapped[int] = mapped_column(Integer, default=1)
    question_id: Mapped[str | None] = mapped_column(String(60))
    audio_path: Mapped[str | None] = mapped_column(String(500))
    transcript: Mapped[str] = mapped_column(Text, default="")
    stt_status: Mapped[str] = mapped_column(String(40), default="manual_transcript")
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    feedback: Mapped[dict] = mapped_column(JSON, default=dict)


class ListeningSession(TimestampMixin, Base):
    __tablename__ = "listening_sessions"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("lsn"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    exercise_id: Mapped[str] = mapped_column(String(60), nullable=False)
    mode: Mapped[str] = mapped_column(String(20), default="practice")
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    details: Mapped[list] = mapped_column(JSON, default=list)


class VocabularyItem(Base):
    __tablename__ = "vocabulary_items"
    __table_args__ = (UniqueConstraint("word", name="uq_vocab_word"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, nullable=False)
    word: Mapped[str] = mapped_column(String(120), nullable=False)
    ipa: Mapped[str] = mapped_column(String(120), default="")
    part_of_speech: Mapped[str] = mapped_column(String(40), default="")
    vietnamese_meaning: Mapped[str] = mapped_column(Text, default="")
    english_definition: Mapped[str] = mapped_column(Text, default="")
    example_sentence: Mapped[str] = mapped_column(Text, default="")
    collocations: Mapped[list] = mapped_column(JSON, default=list)
    synonyms: Mapped[list] = mapped_column(JSON, default=list)
    antonyms: Mapped[list] = mapped_column(JSON, default=list)
    common_mistakes: Mapped[list] = mapped_column(JSON, default=list)
    ielts_topic: Mapped[str] = mapped_column(String(60), default="")
    difficulty_level: Mapped[str] = mapped_column(String(30), default="intermediate")

    def public(self) -> dict[str, Any]:
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


class VocabularyReview(TimestampMixin, Base):
    __tablename__ = "vocabulary_reviews"
    __table_args__ = (Index("ix_review_user_due", "user_id", "due_at"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("rev"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vocab_id: Mapped[str] = mapped_column(ForeignKey("vocabulary_items.id", ondelete="CASCADE"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, default=3)
    interval_days: Mapped[float] = mapped_column(Float, default=1.0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    due_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)


class GrammarTopic(Base):
    __tablename__ = "grammar_topics"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    topic: Mapped[str] = mapped_column(String(80), nullable=False)
    explanation_en: Mapped[str] = mapped_column(Text, default="")
    explanation_vi: Mapped[str] = mapped_column(Text, default="")
    examples: Mapped[list] = mapped_column(JSON, default=list)
    exercises: Mapped[list] = mapped_column(JSON, default=list)
    difficulty_level: Mapped[str] = mapped_column(String(30), default="intermediate")


class Mistake(TimestampMixin, Base):
    __tablename__ = "mistakes"
    __table_args__ = (Index("ix_mistakes_user_category", "user_id", "category", "resolved"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("mis"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    skill: Mapped[str] = mapped_column(String(40), default="general")
    category: Mapped[str] = mapped_column(String(50), default="comprehension")
    source: Mapped[str] = mapped_column(String(60), default="practice")
    question_id: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")
    correction: Mapped[str] = mapped_column(Text, default="")
    occurrences: Mapped[int] = mapped_column(Integer, default=1)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "skill": self.skill,
            "category": self.category,
            "source": self.source,
            "question_id": self.question_id,
            "description": self.description,
            "correction": self.correction,
            "occurrences": self.occurrences,
            "resolved": self.resolved,
            "created_at": self.created_at.isoformat(),
        }


class LearningPlan(TimestampMixin, Base):
    __tablename__ = "learning_plans"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("plan"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    target_band: Mapped[float] = mapped_column(Float, default=6.0)
    plan: Mapped[dict] = mapped_column(JSON, default=dict)
    generated_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)


class ProgressRecord(TimestampMixin, Base):
    __tablename__ = "progress_records"
    __table_args__ = (Index("ix_progress_user_lesson", "user_id", "lesson_id"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("prg"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    lesson_id: Mapped[str] = mapped_column(String(80), nullable=False)
    minutes_spent: Mapped[int] = mapped_column(Integer, default=0)
    completed: Mapped[bool] = mapped_column(Boolean, default=True)
    completed_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)


class StudySession(TimestampMixin, Base):
    __tablename__ = "study_sessions"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("study"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column()
    minutes: Mapped[int] = mapped_column(Integer, default=0)
    activities: Mapped[list] = mapped_column(JSON, default=list)


class KnowledgeDocument(TimestampMixin, Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("doc"))
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    source: Mapped[str] = mapped_column(Text, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)

    chunks: Mapped[list["KnowledgeChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"
    __table_args__ = (Index("ix_chunks_document", "document_id"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("chk"))
    document_id: Mapped[str] = mapped_column(ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list] = mapped_column(JSON, default=list)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)

    document: Mapped[KnowledgeDocument] = relationship(back_populates="chunks")


class Exam(Base):
    __tablename__ = "exams"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    format: Mapped[str] = mapped_column(String(40), default="academic")
    duration_minutes: Mapped[int] = mapped_column(Integer, default=120)
    sections: Mapped[list] = mapped_column(JSON, default=list)
    notes_vi: Mapped[str] = mapped_column(Text, default="")


class ExamSession(TimestampMixin, Base):
    __tablename__ = "exam_sessions"
    __table_args__ = (Index("ix_examsession_user", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("exs"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    exam_id: Mapped[str] = mapped_column(String(60), nullable=False)
    mode: Mapped[str] = mapped_column(String(20), default="full")
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    started_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)
    ends_at: Mapped[datetime] = mapped_column(nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column()
    results: Mapped[dict] = mapped_column(JSON, default=dict)


class AudioAsset(TimestampMixin, Base):
    __tablename__ = "audio_assets"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: uid("aud"))
    exercise_id: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    original_source: Mapped[str] = mapped_column(Text, default="")
    license: Mapped[str] = mapped_column(String(160), default="")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
