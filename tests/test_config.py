from __future__ import annotations

import pytest

from app.core.config import Settings, get_settings


def test_api_key_hashes_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TTS_API_KEY_HASHES", "abc, def ,ghi")
    get_settings.cache_clear()
    assert Settings().api_key_hashes == ["abc", "def", "ghi"]
    get_settings.cache_clear()


def test_api_key_hashes_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TTS_API_KEY_HASHES", "")
    get_settings.cache_clear()
    assert Settings().api_key_hashes == []
    get_settings.cache_clear()


def test_cors_origins_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TTS_CORS_ORIGINS", "http://a.test,http://b.test")
    get_settings.cache_clear()
    assert Settings().cors_origins == ["http://a.test", "http://b.test"]
    get_settings.cache_clear()