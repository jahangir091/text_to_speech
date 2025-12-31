from __future__ import annotations

import io
import wave
from collections.abc import Iterator

import numpy as np
import soundfile as sf

SAMPLE_RATE = 24_000

FORMAT_TO_SF: dict[str, tuple[str, str | None]] = {
    "wav": ("WAV", "PCM_16"),
    "flac": ("FLAC", "PCM_16"),
    "mp3": ("MP3", None),
    "opus": ("OGG", "OPUS"),
}

MIME_TYPES: dict[str, str] = {
    "wav": "audio/wav",
    "flac": "audio/flac",
    "mp3": "audio/mpeg",
    "opus": "audio/ogg",
    "pcm": "audio/L16",
}

FILE_EXT: dict[str, str] = {
    "wav": "wav",
    "flac": "flac",
    "mp3": "mp3",
    "opus": "ogg",
    "pcm": "raw",
}


def _to_float32(samples: np.ndarray) -> np.ndarray:
    if samples.dtype == np.float32:
        return np.clip(samples, -1.0, 1.0)
    if samples.dtype == np.float64:
        return np.clip(samples.astype(np.float32), -1.0, 1.0)
    return samples.astype(np.float32) / np.iinfo(samples.dtype).max


def float_to_pcm16(samples: np.ndarray) -> np.ndarray:
    f = _to_float32(samples)
    return (f * 32767.0).clip(-32768, 32767).astype(np.int16)


def encode_audio(samples: np.ndarray, fmt: str) -> bytes:
    fmt = fmt.lower()
    if fmt == "pcm":
        return float_to_pcm16(samples).tobytes()
    if fmt not in FORMAT_TO_SF:
        raise ValueError(f"Unsupported format: {fmt}")
    fformat, subtype = FORMAT_TO_SF[fmt]
    buf = io.BytesIO()
    data = _to_float32(samples)
    sf.write(buf, data, SAMPLE_RATE, format=fformat, subtype=subtype)
    return buf.getvalue()


def audio_duration_seconds(samples: np.ndarray) -> float:
    return len(samples) / SAMPLE_RATE


def pcm16_stream_header_unknown_size(sample_rate: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"")
    data = bytearray(buf.getvalue())
    data[4:8] = b"\xff\xff\xff\xff"
    data[40:44] = b"\xff\xff\xff\xff"
    return bytes(data)


def stream_pcm_chunks(samples_iter: Iterator[np.ndarray]) -> Iterator[bytes]:
    for chunk in samples_iter:
        yield float_to_pcm16(chunk).tobytes()


def stream_wav_chunks(samples_iter: Iterator[np.ndarray]) -> Iterator[bytes]:
    first = True
    for chunk in samples_iter:
        pcm = float_to_pcm16(chunk).tobytes()
        if first:
            yield pcm16_stream_header_unknown_size()
            first = False
        yield pcm


def parse_range_header(range_header: str | None, file_size: int) -> tuple[int, int] | None:
    if not range_header or not range_header.startswith("bytes="):
        return None
    spec = range_header[6:].strip()
    if "," in spec:
        return None
    start_s, _, end_s = spec.partition("-")
    if start_s and end_s:
        start, end = int(start_s), int(end_s)
    elif start_s:
        start, end = int(start_s), file_size - 1
    else:
        suffix = int(end_s)
        start = max(0, file_size - suffix)
        end = file_size - 1
    if start > end or start >= file_size:
        return None
    end = min(end, file_size - 1)
    return start, end


def content_range(start: int, end: int, total: int) -> str:
    return f"bytes {start}-{end}/{total}"