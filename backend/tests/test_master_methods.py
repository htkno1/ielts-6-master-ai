"""Consolidated skim/scan/locate/full-sentence method and evidence locations."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.services.catalog import (
    listening_exercises,
    locate_evidence,
    master_methods,
    reading_exercises,
)
from rag import master_method_documents, search_chunks, seed_documents


def test_master_dataset_is_complete_and_honest() -> None:
    entries = master_methods()
    assert len(entries) == 6
    assert all(entry.get("rule_vi") and entry.get("steps_vi") for entry in entries)
    assert all(entry.get("verified") is False and entry.get("source") for entry in entries)
    ids = {entry["id"] for entry in entries}
    assert {
        "master_universal_loop",
        "master_skim",
        "master_scan",
        "master_locate",
        "master_full_sentence",
        "master_quick_ref",
    } <= ids


def test_quick_reference_covers_every_reading_type() -> None:
    from app.services.catalog import question_strategies

    reading_types = {entry["type"] for entry in question_strategies() if entry["skill"] == "reading"}
    quick_ref = next(entry for entry in master_methods() if entry["id"] == "master_quick_ref")
    covered = {row["type"] for row in quick_ref["matrix"]}
    assert reading_types <= covered
    assert any("Listening" in row["type"] for row in quick_ref["matrix"])


def test_evidence_location_is_found_in_reading_and_listening() -> None:
    reading = reading_exercises()[0]
    location = locate_evidence(reading, reading["questions"][0], "reading")
    assert location and location["paragraph"] == 1
    assert location["sentence"] == 3
    assert "3,000 residents" in location["text"]

    listening = listening_exercises()[0]
    spoken = locate_evidence(listening, listening["questions"][0], "listening")
    assert spoken and spoken["line"] >= 1
    assert spoken["text"]
    assert locate_evidence({"id": "empty"}, {"evidence": "x"}, "reading") is None


def test_master_endpoint_and_filters(client: TestClient) -> None:
    response = client.get("/api/v1/knowledge/master-methods")
    assert response.status_code == 200
    assert len(response.json()) == 6
    assert all("disclaimer_vi" in item for item in response.json())

    one = client.get("/api/v1/knowledge/master-methods?id=master_full_sentence")
    assert one.status_code == 200
    assert len(one.json()) == 1
    assert "ONE WORD" in " ".join(one.json()[0]["steps_vi"])


def test_question_and_submission_expose_evidence_location(client: TestClient, auth_headers: dict[str, str]) -> None:
    detail = client.get("/api/v1/reading/exercises/read_001")
    assert detail.status_code == 200
    locations = [question.get("location") for question in detail.json()["questions"]]
    assert any(location and location.get("label_vi") for location in locations)

    submitted = client.post(
        "/api/v1/reading/exercises/read_001/submit",
        headers=auth_headers,
        json={"answers": {}, "mode": "practice"},
    )
    assert submitted.status_code == 200, submitted.text
    details = submitted.json()["per_question"]
    assert any(item.get("location", {}).get("paragraph") for item in details if item.get("location"))


def test_master_guides_are_retrievable() -> None:
    guides = [doc for doc in seed_documents() if doc["metadata"].get("kind") == "master_method"]
    assert len(guides) == 6
    assert all(doc["metadata"]["verified"] is False for doc in guides)
    assert len(master_method_documents()) == 6
    results = search_chunks(guides, "skim scan định vị câu bằng chứng full câu", top_k=4)
    assert any(result["metadata"]["kind"] == "master_method" for result in results)
