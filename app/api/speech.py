from __future__ import annotations

import base64
from collections.abc import Iterator
from typing import Annotated

import numpy as np
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response, StreamingResponse

from app.api.deps import authenticated, get_app_state, get_engine, validate_speech_input
from app.core.errors import AppError
from app.schemas.speech import (
    PhonemeChunk,
    PhonemesResponse,
    SpeechRequest,
    SpeechStreamRequest,
    TimestampsResponse,
    WordTimestamp,
)
from app.services.audio import (
    FILE_EXT,
    MIME_TYPES,
    SAMPLE_RATE,
    audio_duration_seconds,
    encode_audio,
    stream_pcm_chunks,
    stream_wav_chunks,
)
from app.services.engine import EngineType, SynthChunk
from app.services.voices import (
    LANGUAGES,
    language_available,
    normalize_language,
    resolve_voice_and_language,
)
from app.state import AppState

router = APIRouter(prefix="/v1", tags=["speech"])


def _collect_with_offset(chunks: list[SynthChunk]) -> tuple[np.ndarray, list[WordTimestamp]]:
    offset = 0.0
    words: list[WordTimestamp] = []
    arrays: list[np.ndarray] = []
    for ch in chunks:
        arrays.append(ch.audio)
        for w in ch.words:
            words.append(
                WordTimestamp(
                    text=str(w["text"]),
                    start=float(w["start"]) + offset,
                    end=float(w["end"]) + offset,
                )
            )
        offset += len(ch.audio) / SAMPLE_RATE
    combined = arrays[0] if len(arrays) == 1 else np.concatenate(arrays)
    return combined, words


@router.post("/speech", operation_id="createSpeech")
def create_speech(
    body: SpeechRequest,
    request: Request,
    _: Annotated[str, Depends(authenticated)],
    state: Annotated[AppState, Depends(get_app_state)],
    engine: Annotated[EngineType, Depends(get_engine)],
) -> Response:
    validate_speech_input(body.text, body.voice, body.language, state.settings.speech_max_chars)
    chunks = list(
        engine.synthesize_chunks(
            body.text, body.voice, body.language, body.speed, priority="interactive"
        )
    )
    audio = engine.combine_chunks(chunks)
    data = encode_audio(audio, body.format)
    ext = FILE_EXT[body.format]
    duration = audio_duration_seconds(audio)
    return Response(
        content=data,
        media_type=MIME_TYPES[body.format],
        headers={
            "Content-Disposition": f'attachment; filename="speech.{ext}"',
            "X-Audio-Duration": f"{duration:.3f}",
            "X-Sample-Rate": str(SAMPLE_RATE),
            "X-Request-ID": getattr(request.state, "request_id", ""),
        },
    )


@router.post("/speech/stream", operation_id="streamSpeech")
def stream_speech(
    body: SpeechStreamRequest,
    request: Request,
    _: Annotated[str, Depends(authenticated)],
    state: Annotated[AppState, Depends(get_app_state)],
    engine: Annotated[EngineType, Depends(get_engine)],
) -> StreamingResponse:
    validate_speech_input(body.text, body.voice, body.language, state.settings.speech_max_chars)

    gen = engine.synthesize_chunks(
        body.text, body.voice, body.language, body.speed, priority="interactive"
    )
    try:
        first_chunk = next(gen)
    except StopIteration as e:
        raise AppError(422, "no_audio", "No audio generated") from e

    def all_chunks() -> Iterator[np.ndarray]:
        yield first_chunk.audio
        for ch in gen:
            yield ch.audio

    if body.format == "pcm":
        stream = stream_pcm_chunks(all_chunks())
        media = "audio/L16"
    else:
        stream = stream_wav_chunks(all_chunks())
        media = MIME_TYPES["wav"]

    return StreamingResponse(
        stream,
        media_type=media,
        headers={
            "X-Sample-Rate": str(SAMPLE_RATE),
            "X-Request-ID": getattr(request.state, "request_id", ""),
        },
    )


@router.post("/speech/timestamps", operation_id="speechWithTimestamps", response_model=TimestampsResponse)
def speech_timestamps(
    body: SpeechRequest,
    _: Annotated[str, Depends(authenticated)],
    state: Annotated[AppState, Depends(get_app_state)],
    engine: Annotated[EngineType, Depends(get_engine)],
) -> TimestampsResponse:
    validate_speech_input(body.text, body.voice, body.language, state.settings.speech_max_chars)
    try:
        _, lang = resolve_voice_and_language(body.voice, body.language)
    except ValueError as e:
        raise AppError(422, "invalid_voice", str(e)) from e
    if not LANGUAGES[lang].get("supports_timestamps"):
        raise AppError(422, "timestamps_unsupported", "Word timestamps are only supported for English")
    chunks = list(
        engine.synthesize_chunks(
            body.text, body.voice, body.language, body.speed, priority="interactive"
        )
    )
    audio, words = _collect_with_offset(chunks)
    data = encode_audio(audio, body.format)
    return TimestampsResponse(
        format=body.format,
        sample_rate=SAMPLE_RATE,
        duration=audio_duration_seconds(audio),
        audio_base64=base64.b64encode(data).decode("ascii"),
        words=words,
    )


@router.post("/phonemes", operation_id="phonemize", response_model=PhonemesResponse)
def phonemes(
    body: SpeechRequest,
    _: Annotated[str, Depends(authenticated)],
    state: Annotated[AppState, Depends(get_app_state)],
    engine: Annotated[EngineType, Depends(get_engine)],
) -> PhonemesResponse:
    validate_speech_input(body.text, body.voice, body.language, state.settings.speech_max_chars)
    if body.language:
        try:
            lang = normalize_language(body.language)
        except ValueError as e:
            raise AppError(422, "invalid_language", str(e)) from e
        ok, msg = language_available(lang)  # type: ignore[arg-type]
        if not ok:
            raise AppError(422, "language_unavailable", msg or "Language unavailable")
    rows = engine.phonemes_only(body.text, body.voice, body.language, body.speed)
    return PhonemesResponse(chunks=[PhonemeChunk(**r) for r in rows])