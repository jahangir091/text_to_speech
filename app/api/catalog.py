from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import authenticated, get_app_state, get_engine
from app.core.errors import AppError
from app.schemas.catalog import LanguageOut, VoiceListResponse, VoiceOut
from app.services.audio import encode_audio
from app.services.engine import EngineType
from app.services.voices import (
    LANGUAGES,
    language_available,
    list_voices,
    voice_catalog,
)
from app.state import AppState

router = APIRouter(prefix="/v1", tags=["catalog"])

PREVIEW_TEXT = "Hello, this is a preview of the Kokoro voice."


@router.get("/languages", operation_id="listLanguages", response_model=list[LanguageOut])
def list_languages(_: Annotated[str, Depends(authenticated)]) -> list[LanguageOut]:
    out: list[LanguageOut] = []
    for code, meta in LANGUAGES.items():
        ok, reason = language_available(code)
        out.append(
            LanguageOut(
                code=code,
                name=str(meta["name"]),
                aliases=list(meta["aliases"]),  # type: ignore[arg-type]
                available=ok,
                supports_timestamps=bool(meta["supports_timestamps"]),
                unavailable_reason=reason,
            )
        )
    return sorted(out, key=lambda x: x.code)


@router.get("/voices", operation_id="listVoices", response_model=VoiceListResponse)
def voices(
    _: Annotated[str, Depends(authenticated)],
    language: str | None = None,
    gender: str | None = None,
) -> VoiceListResponse:
    try:
        items = list_voices(language, gender)
    except ValueError as e:
        raise AppError(422, "invalid_query", str(e)) from e
    voices_out = [
        VoiceOut(
            id=v.id,
            display_name=v.display_name,
            gender=v.gender,
            language_code=v.language_code,
            language_name=str(LANGUAGES[v.language_code]["name"]),
        )
        for v in items
    ]
    return VoiceListResponse(voices=voices_out, total=len(voices_out))


@router.get("/voices/{voice_id}", operation_id="getVoice", response_model=VoiceOut)
def get_voice(voice_id: str, _: Annotated[str, Depends(authenticated)]) -> VoiceOut:
    v = voice_catalog().get(voice_id)
    if not v:
        raise AppError(404, "not_found", f"Voice {voice_id} not found")
    return VoiceOut(
        id=v.id,
        display_name=v.display_name,
        gender=v.gender,
        language_code=v.language_code,
        language_name=str(LANGUAGES[v.language_code]["name"]),
    )


@router.get("/voices/{voice_id}/preview", operation_id="voicePreview")
def voice_preview(
    voice_id: str,
    _: Annotated[str, Depends(authenticated)],
    state: Annotated[AppState, Depends(get_app_state)],
    engine: Annotated[EngineType, Depends(get_engine)],
) -> FileResponse:
    if voice_id not in voice_catalog():
        raise AppError(404, "not_found", f"Voice {voice_id} not found")
    cache_dir = state.settings.jobs_audio_dir / "previews"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / f"{voice_id}.mp3"
    if not cache_path.is_file():
        chunks = list(
            engine.synthesize_chunks(PREVIEW_TEXT, voice_id, None, 1.0, priority="interactive")
        )
        audio = engine.combine_chunks(chunks)
        cache_path.write_bytes(encode_audio(audio, "mp3"))
    return FileResponse(cache_path, media_type="audio/mpeg", filename=f"{voice_id}-preview.mp3")