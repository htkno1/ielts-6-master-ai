from __future__ import annotations

from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator

EmailType = EmailStr


class RegisterRequest(BaseModel):
    email: EmailType
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=160)
    native_language: str | None = Field(default=None, max_length=60)


class LoginRequest(BaseModel):
    email: EmailType
    password: str = Field(max_length=128)


class AnswerItem(BaseModel):
    item_id: str
    value: Any = None


class DiagnosticSubmit(BaseModel):
    answers: list[AnswerItem] = Field(default_factory=list)
    writing_text: str = ""
    speaking_transcript: str = ""


class SubmitRequest(BaseModel):
    mode: str = "practice"
    answers: dict[str, Any] = Field(default_factory=dict)
    time_spent_seconds: int = Field(default=0, ge=0)

    @field_validator("mode")
    @classmethod
    def mode_valid(cls, value: str) -> str:
        if value not in {"practice", "exam"}:
            raise ValueError("mode must be 'practice' or 'exam'")
        return value


class ReviewRequest(BaseModel):
    rating: int = Field(ge=0, le=5)


class GrammarSubmit(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)


class WritingSubmit(BaseModel):
    prompt_id: str
    task_type: str
    essay_text: str = Field(min_length=20, max_length=12000)


class SpeakingSubmit(BaseModel):
    part: int = Field(ge=1, le=3)
    question_id: str | None = None
    audio_filename: str | None = Field(default=None, max_length=255)
    transcript: str | None = None
    duration_seconds: int = Field(default=60, ge=1, le=900)


class AnswerUpdate(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)


class ExamStart(BaseModel):
    mode: str = "full"


class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    source: str = ""
    content: str = Field(min_length=1, max_length=100_000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeSearch(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=25)
    metadata_filter: dict[str, Any] = Field(default_factory=dict)


class AudioAssetCreate(BaseModel):
    exercise_id: str
    file_path: str = Field(min_length=1, max_length=500)
    original_source: str = ""
    license: str = ""


class LessonComplete(BaseModel):
    minutes_spent: int = Field(default=0, ge=0, le=1440)


class FieldValidatorMixin(BaseModel):
    @field_validator("mode", check_fields=False)
    @classmethod
    def mode_valid(cls, value: str) -> str:
        if value not in {"practice", "exam"}:
            raise ValueError("mode must be 'practice' or 'exam'")
        return value
