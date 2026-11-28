"""Unit tests for the AI engine and RAG package (offline paths only)."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from ai_engine.adaptive import classify_mistake, recommend_next, schedule_review
from ai_engine.assessment import assess_speaking, assess_writing
from ai_engine.llm import get_llm_provider
from rag import build_context, chunk_document, embed, format_sources, search_chunks, seed_documents

ESSAY = (
    "Many people believe technology helps students. This essay discusses both sides.\n\n"
    "Firstly, online lessons are very useful because students can watch them at home. "
    "People is often busy and they need flexible study. For example, a learner can watch a lecture twice.\n\n"
    "However, technology can be very distracting. Therefore, teachers should give clear tasks.\n\n"
    "In conclusion, technology is good if we use it carefully."
)


def test_llm_factory_uses_offline_mock_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = get_llm_provider("auto", api_key=None)
    assert provider.provider_name == "mock"
    assert provider.is_available()
    result = provider.complete("Return a short sentence about IELTS.")
    assert isinstance(result, str) and result.strip()


def test_writing_feedback_is_evidence_based_and_not_official() -> None:
    provider = get_llm_provider("mock")
    feedback = assess_writing(prompt="Discuss advantages and disadvantages.", task_type="task2", essay=ESSAY, provider=provider)
    assert set(feedback["criteria"]) == {
        "task_achievement",
        "coherence_cohesion",
        "lexical_resource",
        "grammatical_range_accuracy",
    }
    assert 0.5 <= feedback["estimated_band_range"][0] <= feedback["estimated_band_range"][1] <= 9.0
    assert "official" in feedback["disclaimer"].lower()
    assert feedback["issues"]
    assert feedback["exercise"]
    assert any("corrected" in item for item in feedback["corrected_sentences"])


def test_speaking_short_transcript_does_not_fabricate_evidence() -> None:
    provider = get_llm_provider("mock")
    result = assess_speaking(
        part=1,
        question="Tell me about your home town.",
        transcript="I like it.",
        filler_counts={"um": 0, "uh": 0, "like": 0, "you know": 0, "basically": 0},
        words_per_minute=30.0,
        provider=provider,
    )
    assert set(result["criteria"]) == {
        "fluency_coherence",
        "lexical_resource",
        "grammatical_range_accuracy",
        "pronunciation",
    }
    assert "insufficient" in str(result).lower() or "không" in str(result).lower()
    assert "official" in result["disclaimer"].lower()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("People is arriving tomorrow; the verb agreement is wrong.", "grammar"),
        ("I used the wrong word: 'make a research' should be 'do research'.", "vocabulary"),
        ("I did not understand the main idea of paragraph three.", "comprehension"),
        ("The word stress was placed on the wrong syllable.", "pronunciation"),
        ("The paragraphs are not in a logical order.", "logical"),
        ("I answered a letter with an essay structure.", "task_misunderstanding"),
        ("I ran out of time in the reading test.", "time_management"),
    ],
)
def test_mistake_classifier(text: str, expected: str) -> None:
    assert classify_mistake(text) == expected


def test_srs_resets_on_low_rating() -> None:
    good = schedule_review(current_interval=4, repetitions=3, rating=4)
    bad = schedule_review(current_interval=4, repetitions=3, rating=1)
    assert good["interval_days"] > 4
    assert bad["repetitions"] == 0
    assert datetime.fromisoformat(good["due_at"].replace("Z", "+00:00")).tzinfo == timezone.utc


def test_recommendation_prioritizes_recurring_weakness() -> None:
    now = datetime.now(timezone.utc).isoformat()
    result = recommend_next(
        profile={"weaknesses": ["Speaking fluency"], "estimated_level": "intermediate"},
        attempts=[
            {"skill": "reading", "accuracy": 0.9, "created_at": now},
            {"skill": "speaking", "accuracy": 0.3, "created_at": now},
        ],
        mistakes=[
            {"skill": "speaking", "category": "grammar", "occurrences": 5, "resolved": False},
            {"skill": "speaking", "category": "grammar", "occurrences": 4, "resolved": False},
        ],
        vocabulary=[{"rating": 1, "overdue": True, "due_at": now}],
    )
    assert result["skill"] == "speaking"
    assert result["lesson_id"] and result["exercise_id"]
    assert result["reasons"] and result["daily_targets"]


def test_rag_retrieval_has_sources_and_metadata_filter() -> None:
    docs = seed_documents()
    assert len(docs) >= 6
    assert all(doc["source"] for doc in docs)
    assert all(doc["metadata"].get("verified") is False for doc in docs)
    chunks = []
    for index, doc in enumerate(docs):
        for chunk in chunk_document(doc["content"]):
            chunks.append(
                {
                    **chunk,
                    "title": doc["title"],
                    "source": doc["source"],
                    "metadata": doc["metadata"],
                }
            )
    embedded = embed("writing criteria coherence")
    assert len(embedded) == 512
    results = search_chunks(chunks, "writing criteria", top_k=3)
    assert results and results[0]["source"]
    filtered = search_chunks(chunks, "writing", top_k=3, metadata_filter={"kind": "speaking_criteria_overview"})
    assert all(r["metadata"]["kind"] == "speaking_criteria_overview" for r in filtered)
    assert "Source" in build_context(results) or "source" in build_context(results).lower()
    assert format_sources(results)
