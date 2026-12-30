"""Unit tests for the Cloud DevOps CI/CD Blueprint FastAPI app."""

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_returns_service_metadata():
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "cloud-devops-cicd-blueprint"
    assert body["status"] == "ok"
    assert set(body["endpoints"]) == {"/healthz", "/readyz", "/api/info"}


def test_healthz_returns_ok():
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "timestamp" in body


def test_readyz_returns_ready_by_default(monkeypatch):
    monkeypatch.setenv("APP_READY", "true")
    response = client.get("/readyz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert "timestamp" in body


def test_readyz_returns_503_when_not_ready(monkeypatch):
    monkeypatch.setenv("APP_READY", "false")
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_api_info_returns_runtime_details(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "staging")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    response = client.get("/api/info")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "cloud-devops-cicd-blueprint"
    assert body["environment"] == "staging"
    assert body["log_level"] == "debug"
    assert "python_version" in body
    assert "hostname" in body


def test_unknown_route_returns_404():
    response = client.get("/does-not-exist")
    assert response.status_code == 404
