from __future__ import annotations

import base64

from fastapi.testclient import TestClient

from app.services.job_store import JobStore


def test_health(client_no_auth: TestClient) -> None:
    assert client_no_auth.get("/health/live").status_code == 200
    assert client_no_auth.get("/health/ready").json()["status"] == "ready"


def test_auth_required(client: TestClient) -> None:
    assert client.get("/v1/voices").status_code == 401
    r = client.get("/v1/voices", headers={"X-API-Key": client.api_key})
    assert r.status_code == 200
    assert r.json()["total"] == 54


def test_speech_formats(client: TestClient) -> None:
    headers = {"X-API-Key": client.api_key}
    for fmt in ("wav", "mp3", "flac", "opus", "pcm"):
        r = client.post(
            "/v1/speech",
            headers=headers,
            json={"text": "Hello", "voice": "af_heart", "format": fmt},
        )
        assert r.status_code == 200, fmt
        assert r.headers.get("X-Audio-Duration")


def test_stream_first_chunk(client: TestClient) -> None:
    headers = {"X-API-Key": client.api_key}
    r = client.post(
        "/v1/speech/stream",
        headers=headers,
        json={"text": "One.\n\nTwo.", "voice": "af_heart", "format": "wav"},
    )
    assert r.status_code == 200
    assert r.content[:4] == b"RIFF"


def test_timestamps_english(client: TestClient) -> None:
    headers = {"X-API-Key": client.api_key}
    r = client.post(
        "/v1/speech/timestamps",
        headers=headers,
        json={"text": "Hello", "voice": "af_heart", "format": "wav"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["words"]
    assert base64.b64decode(body["audio_base64"])


def test_timestamps_reject_spanish(client: TestClient) -> None:
    headers = {"X-API-Key": client.api_key}
    r = client.post(
        "/v1/speech/timestamps",
        headers=headers,
        json={"text": "Hola", "voice": "ef_dora", "format": "wav"},
    )
    assert r.status_code == 422


def test_phonemes(client: TestClient) -> None:
    headers = {"X-API-Key": client.api_key}
    r = client.post(
        "/v1/phonemes",
        headers=headers,
        json={"text": "Hello", "voice": "af_heart"},
    )
    assert r.status_code == 200
    assert r.json()["chunks"]


def test_job_lifecycle(client: TestClient, tmp_path) -> None:
    headers = {"X-API-Key": client.api_key, "Idempotency-Key": "job-1"}
    body = {"text": "Long job text", "voice": "af_heart", "format": "wav"}
    r = client.post("/v1/jobs", headers=headers, json=body)
    assert r.status_code == 202
    job_id = r.json()["id"]

    import time

    deadline = time.time() + 10
    status = "queued"
    while time.time() < deadline and status not in ("succeeded", "failed"):
        status = client.get(f"/v1/jobs/{job_id}", headers={"X-API-Key": client.api_key}).json()["status"]
        time.sleep(0.2)
    assert status == "succeeded"
    audio = client.get(f"/v1/jobs/{job_id}/audio", headers={"X-API-Key": client.api_key})
    assert audio.status_code == 200
    assert len(audio.content) > 100

    r2 = client.post("/v1/jobs", headers=headers, json=body)
    assert r2.status_code == 200
    assert r2.json()["id"] == job_id

    bad = client.post(
        "/v1/jobs",
        headers={**headers, "Idempotency-Key": "job-1"},
        json={**body, "voice": "af_bella"},
    )
    assert bad.status_code == 422


def test_job_restart_recovery(tmp_path) -> None:
    from app.core.config import get_settings

    db = tmp_path / "jobs.db"
    store = JobStore(db)
    from app.schemas.jobs import JobCreateRequest

    body = JobCreateRequest(text="x", voice="af_heart")
    rec, _ = store.create_job("k1", body, None, store.hash_request(body))
    store.update_job(rec.id, status="running", progress=0.5)
    assert store.reset_running_to_queued() == 1
    row = store.get_job(rec.id, "k1")
    assert row and row.status == "queued"
    get_settings.cache_clear()


def test_openai_speech(client: TestClient) -> None:
    headers = {"X-API-Key": client.api_key}
    r = client.post(
        "/v1/audio/speech",
        headers=headers,
        json={"model": "kokoro", "input": "Hi", "voice": "alloy", "response_format": "mp3"},
    )
    assert r.status_code == 200
    r2 = client.post(
        "/v1/audio/speech",
        headers=headers,
        json={"model": "kokoro", "input": "Hi", "voice": "af_heart", "response_format": "aac"},
    )
    assert r2.status_code == 400
    assert "error" in r2.json()


def test_rate_limit(client: TestClient, monkeypatch) -> None:
    from app.core.config import get_settings
    from app.core.security import hash_api_key
    from app.main import create_app

    key = client.api_key
    monkeypatch.setenv("TTS_RATE_LIMIT_PER_MINUTE", "2")
    monkeypatch.setenv("TTS_API_KEY_HASHES", hash_api_key(key))
    monkeypatch.setenv("TTS_USE_FAKE_ENGINE", "1")
    get_settings.cache_clear()

    app = create_app(use_fake_engine=True)
    with TestClient(app) as c:
        h = {"X-API-Key": key}
        assert c.get("/v1/voices", headers=h).status_code == 200
        assert c.get("/v1/voices", headers=h).status_code == 200
        third = c.get("/v1/voices", headers=h)
        assert third.status_code == 429
    get_settings.cache_clear()