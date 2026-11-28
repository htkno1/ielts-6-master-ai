"""Every question type must carry a rule and a solving method, end to end."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.services.catalog import (
    listening_exercises,
    question_strategies,
    reading_exercises,
    speaking_questions,
    strategy_for,
    writing_prompts,
)
from rag import chunk_document, search_chunks, seed_documents


def test_every_content_type_has_a_strategy() -> None:
    entries = question_strategies()
    assert len(entries) >= 30
    assert all(entry.get("rule_vi") and entry.get("steps_vi") for entry in entries)
    assert all(entry.get("verified") is False and entry.get("source") for entry in entries)

    for skill, exercises in (("reading", reading_exercises()), ("listening", listening_exercises())):
        for exercise in exercises:
            for question in exercise.get("questions", []):
                assert strategy_for(skill, question.get("type")), (skill, question.get("type"))
    for prompt in writing_prompts():
        assert strategy_for("writing", prompt.get("task_type")), prompt.get("task_type")
    for question in speaking_questions():
        assert strategy_for("speaking", question.get("part")), question.get("part")


def test_types_not_yet_used_in_exercises_also_have_methods() -> None:
    for kind in (
        "Matching Sentence Endings",
        "Note Completion",
        "Table Completion",
        "Flow-chart Completion",
        "Diagram Label Completion",
    ):
        assert strategy_for("reading", kind), kind
    assert strategy_for("listening", "summary_completion")


def test_strategy_endpoint_filters_by_skill_and_type(client: TestClient) -> None:
    all_items = client.get("/api/v1/knowledge/strategies")
    assert all_items.status_code == 200
    assert len(all_items.json()) >= 30
    assert all("disclaimer_vi" in item for item in all_items.json())

    reading = client.get("/api/v1/knowledge/strategies?skill=reading")
    assert reading.status_code == 200
    assert len(reading.json()) == 14
    assert all(item["skill"] == "reading" for item in reading.json())

    filtered = client.get("/api/v1/knowledge/strategies?type=T%2FF%2FNG")
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["steps_vi"]


def test_exercise_and_submission_expose_the_method(client: TestClient, auth_headers: dict[str, str]) -> None:
    detail = client.get("/api/v1/reading/exercises/read_001")
    assert detail.status_code == 200
    assert all(question["strategy"]["rule_vi"] for question in detail.json()["questions"])

    submitted = client.post(
        "/api/v1/reading/exercises/read_001/submit",
        headers=auth_headers,
        json={"answers": {}, "mode": "practice"},
    )
    assert submitted.status_code == 200, submitted.text
    assert all(item["strategy"]["steps_vi"] for item in submitted.json()["per_question"])


def test_strategy_guides_are_indexed_for_retrieval() -> None:
    guides = [doc for doc in seed_documents() if doc["metadata"].get("kind", "").endswith("_question_type_strategies")]
    assert len(guides) == 4
    assert all(doc["metadata"]["verified"] is False for doc in guides)
    chunks = [
        {**chunk, "title": doc["title"], "source": doc["source"], "metadata": doc["metadata"]}
        for doc in guides
        for chunk in chunk_document(doc["content"])
    ]
    results = search_chunks(chunks, "Matching Headings", top_k=5)
    assert any(result["metadata"]["kind"] == "reading_question_type_strategies" for result in results)
