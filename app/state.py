from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.services.engine import FakeTTSEngine, TTSEngine
from app.services.job_runner import JobRunner
from app.services.job_store import JobStore

EngineType = TTSEngine | FakeTTSEngine


@dataclass
class AppState:
    settings: Settings
    engine: EngineType
    job_store: JobStore
    job_runner: JobRunner | None
    rate_limiter: RateLimiter
    use_fake_engine: bool = False