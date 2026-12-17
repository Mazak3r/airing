"""Smoke & health endpoint tests — verifies liveness, readiness, metrics, and secret_key_loaded."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.core.config import get_settings


def _clear_settings_cache() -> None:
    """Invalidate the get_settings() lru_cache so new env vars take effect."""
    get_settings.cache_clear()


def test_root_returns_app_metadata(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "AiRing"
    assert "version" in body
    assert body["env"] == "test"
    assert body["docs"] == "/docs"
    assert body["health"] == "/health"


def test_health_reports_ok(client: TestClient) -> None:
    _clear_settings_cache()
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["app"] == "AiRing"
    assert body["uptime_seconds"] >= 0


def test_health_reports_secret_key_loaded_default(client: TestClient, monkeypatch) -> None:
    """With placeholder SECRET_KEY, /health must report 'default'."""
    monkeypatch.setenv("SECRET_KEY", "change-me-to-random-32-bytes")
    _clear_settings_cache()
    body = client.get("/health").json()
    assert "secret_key_loaded" in body, body
    assert body["secret_key_loaded"] == "default"


def test_health_reports_secret_key_loaded_custom(client: TestClient, monkeypatch) -> None:
    """With a real SECRET_KEY, /health must report 'custom'."""
    monkeypatch.setenv("SECRET_KEY", "real-secret-value")
    _clear_settings_cache()
    body = client.get("/health").json()
    assert body["secret_key_loaded"] == "custom"


def test_readiness_reports_secret_key_loaded(client: TestClient) -> None:
    _clear_settings_cache()
    r = client.get("/health/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("ok", "degraded")
    assert "config" in body["checks"]
    assert body["checks"]["secret_key_loaded"] in ("custom", "default")


def test_metrics_endpoint_format(client: TestClient) -> None:
    r = client.get("/metrics")
    assert r.status_code == 200
    text = r.text
    assert "# HELP airing_alerts_total" in text
    assert "# TYPE airing_alerts_total counter" in text
    assert "airing_uptime_seconds" in text
