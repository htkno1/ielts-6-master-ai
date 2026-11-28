from fastapi.testclient import TestClient

from app.services.catalog import exams as dataset_exams


def test_exam_lifecycle(client: TestClient, auth_headers: dict[str, str]) -> None:
    available = client.get("/api/v1/exams")
    assert available.status_code == 200
    exams = available.json()
    if not exams:
        import pytest

        pytest.skip("Exam dataset not yet available")
    exam = exams[0]
    assert "not an official" in exam["disclaimer"].lower()

    started = client.post(f"/api/v1/exams/{exam['id']}/start", headers=auth_headers, json={"mode": "full"})
    assert started.status_code == 200, started.text
    assert len(started.json()["questions"]) > 0
    session_id = started.json()["session_id"]
    detail = client.get(f"/api/v1/exams/sessions/{session_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["seconds_remaining"] > 0

    saved = client.put(
        f"/api/v1/exams/sessions/{session_id}/answers",
        headers=auth_headers,
        json={"answers": {"q1": "A"}},
    )
    assert saved.status_code == 200, saved.text
    assert client.get(f"/api/v1/exams/sessions/{session_id}", headers=auth_headers).json()["answers"]["q1"] == "A"

    submitted = client.post(f"/api/v1/exams/sessions/{session_id}/submit", headers=auth_headers)
    assert submitted.status_code == 200, submitted.text
    body = submitted.json()
    assert "not official" in body["disclaimer"].lower()
    assert body["total"] > 0
    assert body["manual_review_items"]

    history = client.get("/api/v1/exams/history", headers=auth_headers)
    assert history.status_code == 200
    assert any(row["session_id"] == session_id for row in history.json())


def test_dashboard_and_weekly(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/dashboard", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["score_labels"]["estimated"].lower().startswith("ai estimate")
    assert body["target_band"] == 6.0
    assert "official" in body["disclaimer"].lower()
    weekly = client.get("/api/v1/dashboard/weekly", headers=auth_headers)
    assert weekly.status_code == 200
    assert len(weekly.json()) == 7


def test_knowledge_search_cites_sources(client: TestClient, auth_headers: dict[str, str]) -> None:
    documents = client.get("/api/v1/knowledge/documents")
    assert documents.status_code == 200
    if not documents.json():
        import pytest

        pytest.skip("Knowledge seed not available")
    result = client.post(
        "/api/v1/knowledge/search",
        json={"query": "IELTS writing criteria", "top_k": 3},
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert isinstance(body["sources"], list)
    assert isinstance(body["context"], str)


def test_dataset_ids_are_unique() -> None:
    for exam in dataset_exams():
        ids = [qid for section in exam.get("sections", []) for qid in section.get("question_ids", [])]
        assert len(ids) == len(set(ids)), exam["id"]
