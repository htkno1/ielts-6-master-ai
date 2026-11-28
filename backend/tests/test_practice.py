import pytest
from fastapi.testclient import TestClient

from app.services.catalog import listening_exercises, reading_exercises


def test_reading_exercise_flow(client: TestClient, auth_headers: dict[str, str]) -> None:
    exercises = reading_exercises()
    if not exercises:
        pytest.skip("Reading dataset not yet available")
    exercise = exercises[0]
    detail = client.get(f"/api/v1/reading/exercises/{exercise['id']}")
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert "passage" in body
    assert all("answer" not in question for question in body["questions"])

    answers = {q["id"]: q["answer"] for q in exercise["questions"] if q.get("answer") is not None}
    response = client.post(
        f"/api/v1/reading/exercises/{exercise['id']}/submit",
        headers=auth_headers,
        json={"mode": "exam", "answers": answers, "time_spent_seconds": 120},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["score"] == result["total"] >= 1
    assert result["accuracy"] == 1.0
    assert result["per_question"][0]["evidence"] is not None


def test_reading_mistakes_are_recorded(client: TestClient, auth_headers: dict[str, str]) -> None:
    exercises = reading_exercises()
    if not exercises:
        pytest.skip("Reading dataset not yet available")
    exercise = exercises[0]
    wrong = {q["id"]: "definitely-not-the-answer" for q in exercise["questions"]}
    response = client.post(
        f"/api/v1/reading/exercises/{exercise['id']}/submit",
        headers=auth_headers,
        json={"answers": wrong},
    )
    assert response.status_code == 200, response.text
    assert response.json()["score"] == 0
    mistakes = client.get("/api/v1/mistakes", headers=auth_headers)
    assert mistakes.status_code == 200
    payload = mistakes.json()
    assert any(item["skill"] == "reading" for item in payload), payload


def test_listening_never_claims_audio_without_asset(client: TestClient, auth_headers: dict[str, str]) -> None:
    exercises = listening_exercises()
    if not exercises:
        pytest.skip("Listening dataset not yet available")
    exercise = exercises[0]
    detail = client.get(f"/api/v1/listening/exercises/{exercise['id']}")
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert body["audio_status"] == "not_available"
    assert body["audio_url"] is None
    assert "transcript" not in body

    answers = {q["id"]: q["answer"] for q in exercise["questions"] if q.get("answer") is not None}
    submitted = client.post(
        f"/api/v1/listening/exercises/{exercise['id']}/submit",
        headers=auth_headers,
        json={"answers": answers},
    )
    assert submitted.status_code == 200, submitted.text
    result = submitted.json()
    assert result["score"] == result["total"] >= 1
    assert result["transcript"]
    assert result["audio_status"] == "not_available"


def test_registering_nonexistent_audio_is_rejected(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/listening/assets",
        headers=auth_headers,
        json={"exercise_id": "listen_001", "file_path": "datasets/listening/audio/does-not-exist.mp3", "license": "none"},
    )
    assert response.status_code in (404, 409)
