from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

AudioFormat = Literal["mp3", "wav", "flac", "opus", "pcm"]
StreamFormat = Literal["wav", "pcm"]


class SpeechRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Text to synthesize")
    voice: str = Field(default="af_heart")
    language: str | None = Field(default=None, description="Optional language override (e.g. en-us)")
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


class SpeechStreamRequest(SpeechRequest):
    format: StreamFormat = Field(default="wav", alias="format")  # type: ignore[assignment]


class PhonemeChunk(BaseModel):
    graphemes: str
    phonemes: str


class PhonemesResponse(BaseModel):
    chunks: list[PhonemeChunk]


class WordTimestamp(BaseModel):
    text: str
    start: float
    end: float


class TimestampsResponse(BaseModel):
    format: AudioFormat
    sample_rate: int
    duration: float
    audio_base64: str
    words: list[WordTimestamp]