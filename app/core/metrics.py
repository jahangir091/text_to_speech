from __future__ import annotations

import time
from contextlib import contextmanager

from prometheus_client import Counter, Gauge, Histogram, generate_latest

REQUESTS = Counter(
    "tts_http_requests_total",
    "HTTP requests",
    ["method", "path", "status"],
)
SYNTHESIS_SECONDS = Histogram(
    "tts_synthesis_seconds",
    "Time spent in synthesis",
    ["mode"],
    buckets=(0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60),
)
AUDIO_SECONDS = Counter(
    "tts_audio_seconds_total",
    "Total synthesized audio duration in seconds",
    ["mode"],
)
QUEUE_DEPTH = Gauge("tts_queue_depth", "Pending inference queue depth")
MODEL_READY = Gauge("tts_model_ready", "1 when model is loaded and ready")


@contextmanager
def track_synthesis(mode: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        SYNTHESIS_SECONDS.labels(mode=mode).observe(time.perf_counter() - start)


def metrics_payload() -> bytes:
    return generate_latest()