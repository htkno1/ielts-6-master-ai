from fastapi.testclient import TestClient

from app.core.security import hash_password, verify_password


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_password_hashing() -> None:
    hashed = hash_password("SecurePass123!")
    assert hashed != "SecurePass123!"
    assert verify_password("SecurePass123!", hashed)
    assert not verify_password("wrong", hashed)


def test_register_login_and_me(client: TestClient) -> None:
    email = "newuser@example.com"
    response = client.post("/api/v1/auth/register", json={"email": email, "password": "SecurePass123!"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == email

    duplicate = client.post("/api/v1/auth/register", json={"email": email, "password": "SecurePass123!"})
    assert duplicate.status_code == 409

    wrong = client.post("/api/v1/auth/login", json={"email": email, "password": "bad-password"})
    assert wrong.status_code == 401

    login = client.post("/api/v1/auth/login", json={"email": email, "password": "SecurePass123!"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_protected_endpoint_requires_token(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/dashboard", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_validation_error_shape(client: TestClient) -> None:
    response = client.post("/api/v1/auth/register", json={"email": "not-an-email", "password": "short"})
    assert response.status_code == 422
    assert response.json()["detail"] == "Validation failed"
