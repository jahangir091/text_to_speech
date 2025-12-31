from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TTS_", env_file=".env", extra="ignore")

    api_key_hashes: list[str] | str = Field(default_factory=list)
    host: str = "0.0.0.0"
    port: int = 8000
    enable_docs: bool = True

    repo_id: str = "hexgrad/Kokoro-82M"
    device: str | None = None
    preload_lang: str = "a"
    preload_voice: str = "af_heart"

    speech_max_chars: int = 5000
    job_max_chars: int = 100_000
    queue_max_size: int = 32
    rate_limit_per_minute: int = 60
    max_body_bytes: int = 1_048_576

    jobs_db_path: Path = Path("data/jobs.db")
    jobs_audio_dir: Path = Path("data/audio")
    jobs_ttl_hours: int = 24

    cors_origins: list[str] | str = Field(default_factory=list)
    metrics_public: bool = False

    sample_rate: int = 24_000

    @field_validator("api_key_hashes", "cors_origins", mode="before")
    @classmethod
    def split_csv(cls, v: str | list[str] | None) -> list[str]:
        if v is None:
            return []
        if isinstance(v, str):
            if not v.strip():
                return []
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

    @property
    def auth_enabled(self) -> bool:
        hashes = self.api_key_hashes
        if isinstance(hashes, str):
            return bool(hashes.strip())
        return len(hashes) > 0


@lru_cache
def get_settings() -> Settings:
    return Settings()