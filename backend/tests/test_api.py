from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_settings_endpoints() -> None:
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["market"] == "CN_A"

        s = client.get("/api/settings")
        assert s.status_code == 200
        cfg = s.json()
        assert "llm_base_url" in cfg
        assert len(cfg["presets"]) >= 4

        reps = client.get("/api/reports")
        assert reps.status_code == 200
        assert isinstance(reps.json(), list)
