import uuid

import pytest
from fastapi.testclient import TestClient

from backend.app.database import initialize_schema
from backend.app.main import app, seed_scheme_catalog


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FORMSAATHI_SQLITE_PATH", str(tmp_path / "test.db"))
    initialize_schema()
    seed_scheme_catalog()
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_scheme_catalog(client):
    assert client.get("/api/health").json()["status"] == "ok"
    schemes = client.get("/api/schemes").json()
    assert {scheme["id"] for scheme in schemes} == {"pm-kisan", "pmjay", "pmay-u"}


def test_registration_login_and_validation(client):
    email = f"citizen-{uuid.uuid4().hex}@example.test"
    payload = {"name": "Test Citizen", "email": email, "password": "valid-password-123"}
    registered = client.post("/api/auth/register", json=payload)

    assert registered.status_code == 200
    token = registered.json()["token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).json()["email"] == email
    assert client.post("/api/auth/login", json={"email": email, "password": "valid-password-123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": email, "password": "incorrect-password"}).status_code == 401
    assert client.put("/api/profile", headers={"Authorization": f"Bearer {token}"},
                      json={"age": 999}).status_code == 422
    assert client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    assert client.get("/api/profile", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_demo_sessions_are_isolated_and_progress_persists_until_logout(client):
    first = client.post("/api/auth/demo", json={}).json()
    second = client.post("/api/auth/demo", json={}).json()
    first_headers = {"Authorization": f"Bearer {first['token']}"}
    second_headers = {"Authorization": f"Bearer {second['token']}"}

    assert first["user"]["id"] != second["user"]["id"]
    assert client.put("/api/profile", headers=first_headers, json={"age": 30}).status_code == 200
    assert client.get("/api/profile", headers=first_headers).json()["age"] == 30
    assert client.get("/api/profile", headers=second_headers).json() == {}

    assert client.post("/api/schemes/pm-kisan/save", headers=first_headers).status_code == 200
    overview = client.get("/api/readiness", headers=first_headers).json()
    assert overview["saved_count"] == 1
    assert overview["saved_schemes"][0]["scheme"]["id"] == "pm-kisan"
    assert len(client.get("/api/documents/pm-kisan", headers=first_headers).json()) == 3

    assert client.put("/api/documents/pm-kisan", headers=first_headers,
                      json={"document_id": "aadhaar", "status": "Ready"}).status_code == 200
    assert client.put("/api/documents/pm-kisan", headers=first_headers,
                      json={"document_id": "not-a-document", "status": "Ready"}).status_code == 404
    assert client.delete("/api/schemes/pm-kisan/save", headers=first_headers).json()["saved"] is False
    assert client.post("/api/auth/logout", headers=first_headers).status_code == 200
    assert client.get("/api/profile", headers=first_headers).status_code == 401


def test_preparation_chat_and_dashboard_workflows(client):
    login = client.post("/api/auth/demo", json={}).json()
    headers = {"Authorization": f"Bearer {login['token']}"}

    assert client.put("/api/preparation/pm-kisan", headers=headers,
                      json={"fullName": "Citizen", "mobile": "9876543210"}).status_code == 200
    assert client.get("/api/preparation/pm-kisan", headers=headers).json()["fullName"] == "Citizen"
    assert client.put("/api/preparation/unknown", headers=headers, json={}).status_code == 404
    assert client.post("/api/chat", headers=headers,
                       json={"message": "What documents?", "scheme_id": "pm-kisan", "language": "en"}).status_code == 200
    history = client.get("/api/chat/history?scheme_id=pm-kisan", headers=headers).json()
    assert [entry["role"] for entry in history] == ["user", "assistant"]
    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["saved_schemes"] == 0
    assert "recommendations" in dashboard
    assert client.get("/api/profile").status_code == 401
