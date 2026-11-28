from fastapi.testclient import TestClient

from app.services.catalog import diagnostic_questions


def test_diagnostic_questions_include_disclaimer(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/diagnostic/questions", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert "official" in body["disclaimer"].lower()
    keys = {section["key"] for section in body["sections"]}
    assert {"listening", "reading", "writing", "speaking"} <= keys
    listening = next(s for s in body["sections"] if s["key"] == "listening")
    assert any(item.get("audio_status") == "text_proxy" for item in listening["items"])


def test_diagnostic_submit_creates_estimate(client: TestClient, auth_headers: dict[str, str]) -> None:
    answers = []
    for question in diagnostic_questions():
        if question.get("answer") is not None:
            answers.append({"item_id": question["id"], "value": question["answer"]})
    response = client.post(
        "/api/v1/diagnostic/submit",
        headers=auth_headers,
        json={
            "answers": answers,
            "writing_text": (
                "Many students believe that technology improves education. "
                "This essay will discuss two main reasons.\n\n"
                "Firstly, online resources give learners access to information. "
                "For example, a student can watch a lecture from another country. "
                "Secondly, digital tools help teachers give faster feedback. "
                "However, students must use these tools carefully.\n\n"
                "In conclusion, technology is helpful when it is used with clear goals."
            ),
            "speaking_transcript": (
                "I think learning English is important because it helps me communicate. "
                "I usually practice with my friends every week and I watch short videos. "
                "Um, sometimes I find it difficult, but I keep trying."
            ),
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["profile_id"].startswith("prof_")
    assert body["confidence"] in {"low", "medium"}
    assert isinstance(body["priorities"], list) and body["priorities"]
    assert len(body["schedule"]) == 7
    assert "not an official" in body["disclaimer"].lower()
    ranges = [v["estimated_range"] for v in body["estimates"].values() if v.get("estimated_range")]
    assert ranges and all(1.0 <= r[0] <= r[1] <= 9.0 for r in ranges)

    latest = client.get("/api/v1/diagnostic/latest", headers=auth_headers)
    assert latest.status_code == 200
    assert latest.json()["id"] == body["profile_id"]


def test_empty_diagnostic_never_fabricates_score(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "empty@example.com", "password": "SecurePass123!"},
    )
    token = response.json()["access_token"]
    result = client.post(
        "/api/v1/diagnostic/submit",
        headers={"Authorization": f"Bearer {token}"},
        json={"answers": []},
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["overall_estimated_range"] is None
    assert body["estimated_level"] == "unestimated (insufficient evidence)"
