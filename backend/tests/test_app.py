import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend import app as tasking_app  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Use an isolated database and local-only auth settings for every test."""
    monkeypatch.setattr(tasking_app, "DB_PATH", tmp_path / "tasking-test.sqlite3")
    monkeypatch.setattr(tasking_app, "API_TOKEN", "")
    monkeypatch.setattr(tasking_app, "LLM_API_KEY", "")
    with TestClient(tasking_app.app) as test_client:
        yield test_client


def test_health_is_public_and_reports_service(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["service"] == "tasking-api"


def test_security_headers_are_present(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_homepage_and_pwa_manifest_are_served(client):
    page = client.get("/")
    manifest = client.get("/manifest.webmanifest")
    assert page.status_code == 200
    assert "TASKING" in page.text
    assert manifest.status_code == 200
    assert manifest.json()["short_name"] == "TASKING"


def test_config_reports_plan_only_mode(client):
    response = client.get("/api/config")
    assert response.status_code == 200
    body = response.json()
    assert body["execution_enabled"] is False
    assert body["mode"] == "planning-preview"


def test_chat_fails_closed_and_persists_blocked_task(client):
    response = client.post(
        "/api/chat",
        json={"message": "Prepare a project launch plan"},
    )
    assert response.status_code == 503
    tasks = client.get("/api/tasks").json()["tasks"]
    assert len(tasks) == 1
    assert tasks[0]["status"] == "blocked"
    assert tasks[0]["error_code"] == "http_503"


def test_chat_saves_a_valid_plan_and_task_can_be_cancelled(client, monkeypatch):
    async def fake_plan(_message):
        return tasking_app.Plan(
            summary="Prepare a launch checklist",
            steps=["Identify launch goals", "Draft checklist"],
            risks=["Confirm launch date"],
            requires_approval=True,
            expected_outputs=["Launch checklist"],
        )

    monkeypatch.setattr(tasking_app, "make_plan", fake_plan)
    response = client.post(
        "/api/chat",
        json={"message": "Prepare a project launch checklist"},
    )
    assert response.status_code == 200
    task = response.json()
    assert task["status"] == "planned"
    assert task["plan"]["summary"] == "Prepare a launch checklist"

    cancelled = client.post(f"/api/tasks/{task['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    fetched = client.get(f"/api/tasks/{task['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "cancelled"


def test_shared_token_protects_task_endpoints(client, monkeypatch):
    monkeypatch.setattr(tasking_app, "API_TOKEN", "test-only-secret")
    assert client.get("/api/config").status_code == 401
    assert client.get("/api/tasks").status_code == 401

    headers = {"Authorization": "Bearer test-only-secret"}
    assert client.get("/api/config", headers=headers).status_code == 200
    assert client.get("/api/tasks", headers=headers).status_code == 200


def test_chat_rejects_oversized_prompt(client):
    response = client.post("/api/chat", json={"message": "x" * 8001})
    assert response.status_code == 422
