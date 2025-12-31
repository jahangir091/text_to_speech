from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

OpenAIFormat = Literal["mp3", "opus", "aac", "flac", "wav", "pcm"]


class OpenAISpeechRequest(BaseModel):
    model: str = Field(default="kokoro")
    input: str = Field(..., min_length=1)
    voice: str = Field(default="af_heart")
    response_format: OpenAIFormat = "mp3"
    speed: float = Field(default=1.0, ge=0.25, le=4.0)

    @field_validator("input")
    @classmethod
    def strip_input(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("input must not be blank")
        return v


class OpenAIModel(BaseModel):
    id: str
    object: str = "model"
    created: int = 0
    owned_by: str = "kokoro"


class OpenAIModelList(BaseModel):
    object: str = "list"
    data: list[OpenAIModel]


class OpenAIErrorBody(BaseModel):
    message: str
    type: str
    param: str | None = None
    code: str | None = None


class OpenAIErrorResponse(BaseModel):
    error: OpenAIErrorBody