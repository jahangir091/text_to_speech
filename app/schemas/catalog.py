from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Gender = Literal["female", "male"]


class LanguageOut(BaseModel):
    code: str
    name: str
    aliases: list[str]
    available: bool
    supports_timestamps: bool
    unavailable_reason: str | None = None


class VoiceOut(BaseModel):
    id: str
    display_name: str
    gender: Gender
    language_code: str
    language_name: str


class VoiceListResponse(BaseModel):
    voices: list[VoiceOut]
    total: int