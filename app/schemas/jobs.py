from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.speech import AudioFormat, SpeechRequest

JobStatus = Literal["queued", "running", "succeeded", "failed"]


class JobCreateRequest(BaseModel):
    text: str = Field(..., min_length=1)
    voice: str = Field(default="af_heart")
    language: str | None = None
    speed: float = Field(default=1.0, ge=0.25, le=4.0)
    format: AudioFormat = Field(default="mp3", alias="format")

    model_config = {"populate_by_name": True}

    @field_validator("text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("text must not be blank")
        return v

    def to_speech_request(self) -> SpeechRequest:
        return SpeechRequest(
            text=self.text,
            voice=self.voice,
            language=self.language,
            speed=self.speed,
            format=self.format,
        )


class JobOut(BaseModel):
    id: str
    status: JobStatus
    created_at: str
    updated_at: str
    progress: float = Field(ge=0, le=1)
    error: str | None = None
    format: AudioFormat
    voice: str
    language: str | None = None
    text_length: int
    audio_url: str | None = None


class JobListResponse(BaseModel):
    jobs: list[JobOut]
    next_cursor: str | None = None