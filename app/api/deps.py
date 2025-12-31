from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import require_api_key
from app.services.job_store import JobStore
from app.services.voices import resolve_voice_and_language
from app.state import AppState, EngineType


def get_app_state(request: Request) -> AppState:
    return request.app.state.ctx


def get_engine(state: Annotated[AppState, Depends(get_app_state)]) -> EngineType:
    return state.engine


def get_job_store(state: Annotated[AppState, Depends(get_app_state)]) -> JobStore:
    return state.job_store


def get_settings_dep() -> Settings:
    return get_settings()


async def authenticated(
    request: Request,
    key_id: Annotated[str, Depends(require_api_key)],
    state: Annotated[AppState, Depends(get_app_state)],
) -> str:
    state.rate_limiter.check(key_id)
    return key_id


def validate_speech_input(
    text: str,
    voice: str,
    language: str | None,
    max_chars: int,
) -> tuple[str, str | None]:
    if len(text) > max_chars:
        raise AppError(413, "text_too_long", f"Text exceeds {max_chars} characters")
    try:
        resolve_voice_and_language(voice, language)
    except ValueError as e:
        raise AppError(422, "invalid_voice", str(e)) from e
    return text, language