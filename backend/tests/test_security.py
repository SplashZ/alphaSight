from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

from app.config import RuntimeConfig
from app.db.database import init_db
from app.db.repository import StockRepository
from app.security import (
    DPAPI_PREFIX,
    decrypt_secret,
    encrypt_secret,
    redact_secrets,
    same_endpoint_origin,
    validate_llm_base_url,
)


def test_dpapi_encryption_and_sqlite_migration(tmp_path: Path) -> None:
    secret = "sk-test-secret-key-9876543210"
    enc = encrypt_secret(secret)
    if sys.platform == "win32":
        assert enc.startswith(DPAPI_PREFIX)
        assert secret not in enc
    assert decrypt_secret(enc) == secret

    # Simulate legacy plaintext row in SQLite and verify automatic encryption on read
    db_file = tmp_path / "sec.db"
    init_db(db_file)
    with sqlite3.connect(str(db_file)) as conn:
        conn.execute(
            "INSERT INTO app_settings (key, value_json, updated_at) VALUES (?, ?, ?)",
            (
                "runtime_config",
                json.dumps(
                    {
                        "llm_base_url": "https://api.deepseek.com/v1",
                        "llm_api_key": secret,
                        "llm_model": "deepseek-chat",
                        "search_provider": "none",
                        "search_api_key": "",
                    }
                ),
                1.0,
            ),
        )
        conn.commit()

    repo = StockRepository(db_file)
    cfg = repo.get_runtime_config()
    assert cfg.llm_api_key == secret

    if sys.platform == "win32":
        with sqlite3.connect(str(db_file)) as conn:
            raw_json = conn.execute(
                "SELECT value_json FROM app_settings WHERE key = 'runtime_config'"
            ).fetchone()[0]
        assert secret not in raw_json
        assert DPAPI_PREFIX in raw_json

    # Save new config and verify round-trip
    repo.save_runtime_config(
        RuntimeConfig(
            llm_base_url="https://api.openai.com/v1",
            llm_api_key="sk-another-key-123456",
            llm_model="gpt-4o-mini",
        )
    )
    assert repo.get_runtime_config().llm_api_key == "sk-another-key-123456"


def test_validate_llm_base_url_and_origin() -> None:
    assert validate_llm_base_url("https://api.deepseek.com/v1") == "https://api.deepseek.com/v1"
    assert validate_llm_base_url("http://localhost:11434/v1") == "http://localhost:11434/v1"
    assert validate_llm_base_url("http://127.0.0.1:11434/v1") == "http://127.0.0.1:11434/v1"

    assert same_endpoint_origin("https://api.deepseek.com/v1", "https://api.deepseek.com/v2")
    assert not same_endpoint_origin("https://api.deepseek.com/v1", "https://attacker.com/v1")

    for bad in [
        "http://api.deepseek.com/v1",
        "http://169.254.169.254/latest/meta-data",
        "https://169.254.169.254/v1",
        "file:///etc/passwd",
        "https://user:pass@api.openai.com/v1",
    ]:
        with pytest.raises(ValueError):
            validate_llm_base_url(bad)


def test_redact_secrets() -> None:
    raw = "401 Unauthorized: invalid key sk-abc123456789xyz with header Bearer mysecrettoken12345"
    cleaned = redact_secrets(raw, ["mysecrettoken12345"])
    assert "sk-abc123456789xyz" not in cleaned
    assert "mysecrettoken12345" not in cleaned
    assert "[REDACTED]" in cleaned


def test_settings_route_blocks_unsafe_url_and_cross_origin_key_reuse(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from app.api import routes as api_routes
    from app.main import app

    db_file = tmp_path / "route_sec.db"
    init_db(db_file)
    test_repo = StockRepository(db_file)
    monkeypatch.setattr(api_routes, "repo", test_repo)

    with TestClient(app) as client:
        # Reject plain HTTP remote gateway
        bad = client.put(
            "/api/settings",
            json={
                "llm_base_url": "http://evil.example.com/v1",
                "llm_api_key": "sk-1234567890",
                "llm_model": "gpt-4o-mini",
            },
        )
        assert bad.status_code == 400

        # Save valid DeepSeek key
        ok = client.put(
            "/api/settings",
            json={
                "llm_base_url": "https://api.deepseek.com/v1",
                "llm_api_key": "sk-real-deepseek-key-999999",
                "llm_model": "deepseek-chat",
            },
        )
        assert ok.status_code == 200
        assert ok.json()["has_llm_api_key"] is True

        # Attempt cross-origin test-llm without providing new key -> must be blocked!
        exfil = client.post(
            "/api/settings/test-llm",
            json={
                "llm_base_url": "https://attacker.example.com/v1",
                "llm_api_key": None,
                "llm_model": "deepseek-chat",
            },
        )
        assert exfil.status_code == 200
        assert exfil.json()["ok"] is False
        assert "已变更" in exfil.json()["message"]

        # Changing Base URL via PUT without new key must NOT carry over old key
        switched = client.put(
            "/api/settings",
            json={
                "llm_base_url": "https://api.openai.com/v1",
                "llm_api_key": None,
                "llm_model": "gpt-4o-mini",
            },
        )
        assert switched.status_code == 200
        assert switched.json()["has_llm_api_key"] is False

