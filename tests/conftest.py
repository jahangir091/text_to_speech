from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import generate_api_key, hash_api_key
from app.main import create_app


@pytest.fixture
def api_key() -> str:
    return generate_api_key()


@pytest.fixture
def client(tmp_path: Path, api_key: str, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db = tmp_path / "jobs.db"
    audio = tmp_path / "audio"
    monkeypatch.setenv("TTS_USE_FAKE_ENGINE", "1")
    monkeypatch.setenv("TTS_API_KEY_HASHES", hash_api_key(api_key))
    monkeypatch.setenv("TTS_JOBS_DB_PATH", str(db))
    monkeypatch.setenv("TTS_JOBS_AUDIO_DIR", str(audio))
    monkeypatch.setenv("TTS_RATE_LIMIT_PER_MINUTE", "1000")
    get_settings.cache_clear()
    app = create_app(use_fake_engine=True)
    with TestClient(app) as c:
        c.api_key = api_key  # type: ignore[attr-defined]
        yield c
    get_settings.cache_clear()


@pytest.fixture
def client_no_auth(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("TTS_USE_FAKE_ENGINE", "1")
    monkeypatch.delenv("TTS_API_KEY_HASHES", raising=False)
    monkeypatch.setenv("TTS_JOBS_DB_PATH", str(tmp_path / "jobs.db"))
    monkeypatch.setenv("TTS_JOBS_AUDIO_DIR", str(tmp_path / "audio"))
    get_settings.cache_clear()
    app = create_app(use_fake_engine=True)
    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()