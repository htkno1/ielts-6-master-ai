import pytest
from fastapi.testclient import TestClient

from app.services.catalog import speaking_questions, writing_prompts

ESSAY = (
    "Many people think that university education should be free for everyone. "
    "I partly agree with this idea because it can reduce inequality, "
    "but it may also create problems for public spending.\n\n"
    "On the one hand, free tuition gives students from low-income families a fair chance. "
    "For instance, a student who does not need to work full-time can focus on study. "
    "This can improve social mobility and reduce long-term poverty.\n\n"
    "On the other hand, governments must find money from taxes. "
    "If too much money is spent on universities, hospitals and schools may receive less. "
    "Therefore, a better solution could be a means-tested grant system.\n\n"
    "In conclusion, free education has clear benefits, but a targeted approach is more realistic."
)


def test_writing_submission(client: TestClient, auth_headers: dict[str, str]) -> None:
    prompts = writing_prompts()
    if not prompts:
        pytest.skip("Writing dataset not yet available")
    prompt = next((p for p in prompts if p.get("task_type") == "task2"), prompts[0])
    response = client.post(
        "/api/v1/writing/submissions",
        headers=auth_headers,
        json={"prompt_id": prompt["id"], "task_type": prompt["task_type"], "essay_text": ESSAY},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["submission_id"].startswith("wr_")
    assert set(body["criteria"]) >= {
        "task_achievement",
        "coherence_cohesion",
        "lexical_resource",
        "grammatical_range_accuracy",
    }
    assert "not an official" in body["disclaimer"].lower() or "không phải" in body["disclaimer"]
    assert isinstance(body["issues"], list)
    assert body["exercise"]

    submissions = client.get("/api/v1/writing/submissions", headers=auth_headers)
    assert submissions.status_code == 200
    assert any(item["id"] == body["submission_id"] for item in submissions.json())


def test_speaking_session_and_followup(client: TestClient, auth_headers: dict[str, str]) -> None:
    questions = speaking_questions()
    question = questions[0] if questions else None
    if question:
        part = question["part"]
        qid = question["id"]
    else:
        part, qid = 1, None
    response = client.post(
        "/api/v1/speaking/sessions",
        headers=auth_headers,
        json={
            "part": part,
            "question_id": qid,
            "transcript": (
                "I usually spend time with my family on weekends. We often cook together "
                "and then watch a film. Um, I like it because it is relaxing and we can talk "
                "about our week. Sometimes my friends join us, but not very often."
            ),
            "duration_seconds": 60,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["session_id"].startswith("spk_")
    assert body["metrics"]["word_count"] > 10
    assert set(body["criteria"]) >= {
        "fluency_coherence",
        "lexical_resource",
        "grammatical_range_accuracy",
        "pronunciation",
    }
    assert "stt_status" in body

    followup = client.post(f"/api/v1/speaking/sessions/{body['session_id']}/followup", headers=auth_headers)
    assert followup.status_code == 200
    assert "improved_answer" not in followup.json()

    sessions = client.get("/api/v1/speaking/sessions", headers=auth_headers)
    assert sessions.status_code == 200
    assert any(s["id"] == body["session_id"] for s in sessions.json())
