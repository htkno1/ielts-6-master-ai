from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Absolute path so the engine and the cleanup fixture target the same file,
# regardless of the directory pytest was launched from.
os.environ["DATABASE_URL"] = f"sqlite:///{str(ROOT / 'test_ielts.db').replace(os.sep, '/')}"
os.environ["ENVIRONMENT"] = "test"
os.environ["SECRET_KEY"] = "unit-test-secret-key-not-for-production"

import sys  # noqa: E402

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    db_path = ROOT / "test_ielts.db"
    if db_path.exists():
        db_path.unlink()
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    email = "learner@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecurePass123!", "full_name": "Test Learner", "native_language": "vi"},
    )
    if response.status_code == 409:
        response = client.post("/api/v1/auth/login", json={"email": email, "password": "SecurePass123!"})
    assert response.status_code in (200, 201), response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
