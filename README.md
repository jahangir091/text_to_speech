# Kokoro-82M (local TTS)

[hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via the [`kokoro`](https://pypi.org/project/kokoro/) Python package.

Includes a **FastAPI** service (`app/`) for frontends and other microservices: synthesis, streaming, background jobs, voice catalog, and OpenAI-compatible `/v1/audio/speech`.

## Setup

```powershell
cd C:\Users\u1183462\iqvia_projects\kokoro-82m
python -m venv .venv
.\.venv\Scripts\pip.exe install --index-url https://pypi.org/simple -r requirements.txt
.\.venv\Scripts\pip.exe install --index-url https://pypi.org/simple -r requirements-dev.txt
.\.venv\Scripts\pip.exe install --index-url https://pypi.org/simple "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
```

Use `--index-url https://pypi.org/simple` if corporate pip points at CodeArtifact.

Copy `.env.example` to `.env` and set `TTS_API_KEY_HASHES` (generate a key with `scripts/generate_api_key.py`).

Optional: `set HF_TOKEN=...` for faster Hugging Face downloads.

Optional Japanese/Chinese: `pip install -r requirements-cjk.txt`

## CLI

```powershell
.\.venv\Scripts\python.exe run_tts.py --out sample.wav
.\.venv\Scripts\python.exe run_tts.py --text "Hello from Kokoro." --voice af_heart --out hello.wav
```

Voices and language codes: Kokoro docs on Hugging Face (`lang` `a` = American English).

## API server

Run with **one worker** (model and job runner are in-process):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

- OpenAPI: http://localhost:8000/docs
- Liveness: `GET /health/live`
- Readiness: `GET /health/ready` (503 until the model is loaded)

### Authentication

Send `X-API-Key: <key>` or `Authorization: Bearer <key>`. If `TTS_API_KEY_HASHES` is empty, auth is disabled (development only).

### Examples

```powershell
$key = "kok_..."   # from generate_api_key.py
curl -X POST http://localhost:8000/v1/speech -H "X-API-Key: $key" -H "Content-Type: application/json" -d "{\"text\":\"Hello\",\"voice\":\"af_heart\",\"format\":\"mp3\"}" --output hello.mp3
curl http://localhost:8000/v1/voices -H "X-API-Key: $key"
```

```python
import httpx

r = httpx.post(
    "http://localhost:8000/v1/speech",
    headers={"X-API-Key": key},
    json={"text": "Hello", "voice": "af_heart", "format": "wav"},
)
r.raise_for_status()
open("out.wav", "wb").write(r.content)
```

```javascript
const res = await fetch("http://localhost:8000/v1/speech", {
  method: "POST",
  headers: { "X-API-Key": key, "Content-Type": "application/json" },
  body: JSON.stringify({ text: "Hello", voice: "af_heart", format: "mp3" }),
});
const blob = await res.blob();
```

OpenAI SDK (same host, `/v1` base path):

```python
from openai import OpenAI

client = OpenAI(api_key=key, base_url="http://localhost:8000/v1")
audio = client.audio.speech.create(model="kokoro", voice="alloy", input="Hello")
audio.stream_to_file("speech.mp3")
```

### Main routes

| Route | Purpose |
|-------|---------|
| `POST /v1/speech` | Synthesize to `mp3`, `wav`, `flac`, `opus`, or `pcm` |
| `POST /v1/speech/stream` | Chunked `wav` or `pcm` stream |
| `POST /v1/speech/timestamps` | JSON + base64 audio with word timings (English) |
| `POST /v1/phonemes` | Phoneme chunks without audio |
| `POST /v1/jobs` | Background synthesis for long text |
| `GET /v1/voices`, `/v1/languages` | Discovery |
| `POST /v1/audio/speech` | OpenAI-compatible TTS |

Errors use RFC 9457 `application/problem+json` (OpenAI-shaped errors on `/v1/audio/speech`).

## Web UI (`frontend/`)

React studio for live synthesis, voice browsing, and long-form jobs. The dev server proxies `/api` to the FastAPI backend and injects your API key **on the server only** (never in the browser bundle).

```powershell
# Terminal 1 — API (see above)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1

# Terminal 2 — UI
cd frontend
copy .env.example .env.local
# Edit .env.local: set KOKORO_API_KEY to the raw key from generate_api_key.py
npm install
npm run dev
```

Open http://127.0.0.1:5173 . Bind the proxy to localhost; anyone who can reach your machine on that port could use your key.

Frontend checks:

```powershell
cd frontend
npm run typecheck
npm run test
npm run build
```

Regenerate OpenAPI types when the API is running: `npm run gen:api`

## Tests

```powershell
.\.venv\Scripts\ruff.exe check app tests scripts
.\.venv\Scripts\python.exe -m pytest -m "not model"
.\.venv\Scripts\python.exe -m pytest -m model
```

Fast tests use `TTS_USE_FAKE_ENGINE=1` (no model load). Model tests load Kokoro and can take several minutes.

## Docker

```bash
docker build -t kokoro-tts .
docker run -p 8000:8000 -e TTS_API_KEY_HASHES=<sha256> -v kokoro-data:/app/data kokoro-tts
```

Pre-download weights for air-gapped builds: `python scripts/download_models.py`

## Output

`sample.wav` was generated on first setup (~11 s of speech at 24 kHz).