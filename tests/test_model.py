from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


@pytest.mark.model
def test_real_speech_wav() -> None:
    if os.getenv("TTS_SKIP_MODEL_TESTS", "").lower() in ("1", "true"):
        pytest.skip("model tests disabled")
    get_settings.cache_clear()
    app = create_app(use_fake_engine=False)
    with TestClient(app, raise_server_exceptions=False) as client:
        ready = client.get("/health/ready")
        if ready.status_code == 503:
            pytest.skip("model not loaded in time")
        r = client.post(
            "/v1/speech",
            json={"text": "Hello from Kokoro.", "voice": "af_heart", "format": "wav"},
        )
        assert r.status_code == 200
        assert r.content[:4] == b"RIFF"
    get_settings.cache_clear()