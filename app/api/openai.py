from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response

from app.api.deps import authenticated, get_app_state, get_engine, validate_speech_input
from app.core.errors import AppError
from app.schemas.openai import OpenAIModelList, OpenAISpeechRequest
from app.schemas.speech import SpeechRequest
from app.services.audio import (
    FILE_EXT,
    MIME_TYPES,
    SAMPLE_RATE,
    audio_duration_seconds,
    encode_audio,
)
from app.services.engine import EngineType
from app.services.voices import OPENAI_VOICE_MAP, parse_voice_blend
from app.state import AppState

router = APIRouter(prefix="/v1", tags=["openai"])


def openai_error(status: int, message: str, code: str, param: str | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"message": message, "type": "invalid_request_error", "param": param, "code": code}},
    )


def map_openai_voice(voice: str) -> str:
    v = voice.strip().lower()
    if v in OPENAI_VOICE_MAP:
        return OPENAI_VOICE_MAP[v]
    try:
        return parse_voice_blend(voice)
    except ValueError as e:
        raise AppError(422, "invalid_voice", str(e)) from e


@router.get("/models", operation_id="openaiListModels", response_model=OpenAIModelList)
def list_models(_: Annotated[str, Depends(authenticated)]) -> OpenAIModelList:
    from app.schemas.openai import OpenAIModel

    return OpenAIModelList(data=[OpenAIModel(id="kokoro")])


@router.post("/audio/speech", operation_id="openaiCreateSpeech")
def openai_speech(
    body: OpenAISpeechRequest,
    request: Request,
    _: Annotated[str, Depends(authenticated)],
    state: Annotated[AppState, Depends(get_app_state)],
    engine: Annotated[EngineType, Depends(get_engine)],
):
    if body.model not in ("kokoro", "tts-1", "tts-1-hd"):
        return openai_error(400, f"Unknown model: {body.model}", "model_unknown", "model")
    if body.response_format == "aac":
        return openai_error(400, "AAC is not supported", "unsupported_format", "response_format")
    fmt = body.response_format
    if fmt not in ("mp3", "wav", "flac", "opus", "pcm"):
        return openai_error(400, f"Unsupported format: {fmt}", "unsupported_format", "response_format")

    try:
        kokoro_voice = map_openai_voice(body.voice)
    except AppError as e:
        return openai_error(400, e.detail, e.code, "voice")

    speech = SpeechRequest(
        text=body.input,
        voice=kokoro_voice,
        language=None,
        speed=body.speed,
        format=fmt,  # type: ignore[arg-type]
    )
    try:
        validate_speech_input(speech.text, speech.voice, speech.language, state.settings.speech_max_chars)
    except AppError as e:
        return openai_error(e.status, e.detail, e.code)

    chunks = list(
        engine.synthesize_chunks(
            speech.text, speech.voice, speech.language, speech.speed, priority="interactive"
        )
    )
    audio = engine.combine_chunks(chunks)
    data = encode_audio(audio, fmt)
    duration = audio_duration_seconds(audio)
    return Response(
        content=data,
        media_type=MIME_TYPES[fmt],
        headers={
            "Content-Disposition": f'attachment; filename="speech.{FILE_EXT[fmt]}"',
            "X-Audio-Duration": f"{duration:.3f}",
            "X-Sample-Rate": str(SAMPLE_RATE),
            "X-Request-ID": getattr(request.state, "request_id", ""),
        },
    )