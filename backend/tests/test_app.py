import os
import tempfile
import sys
from pathlib import Path

# Isolate the test database before importing the application module.
os.environ["TASKING_ENV"] = "test"
os.environ.pop("TASKING_API_TOKEN", None)
os.environ.pop("TASKING_LLM_API_KEY", None)
os.environ["TASKING_DATABASE_PATH"] = str(
    Path(tempfile.gettempdir()) / "tasking-api-tests.sqlite3"
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fastapi.testclient import TestClient  # noqa: E402
from backend.app import app  # noqa: E402


def test_health_is_public_and_reports_service():
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["service"] == "tasking-api"


def test_homepage_is_served():
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "TASKING" in response.text


def test_config_reports_plan_only_mode():
    with TestClient(app) as client:
        response = client.get("/api/config")
    assert response.status_code == 200
    body = response.json()
    assert body["execution_enabled"] is False
    assert body["mode"] == "planning-preview"


def test_chat_fails_closed_without_model_provider():
    with TestClient(app) as client:
        response = client.post("/api/chat", json={"message": "Prepare a project launch plan"})
        assert response.status_code == 503
        tasks = client.get("/api/tasks").json()["tasks"]
    assert any(task["status"] == "blocked" for task in tasks)
