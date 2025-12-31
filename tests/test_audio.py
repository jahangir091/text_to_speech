from __future__ import annotations

import numpy as np

from app.services.audio import encode_audio, parse_range_header


def test_encode_wav_mp3() -> None:
    samples = (0.1 * np.sin(np.linspace(0, 1, 2400))).astype(np.float32)
    wav = encode_audio(samples, "wav")
    mp3 = encode_audio(samples, "mp3")
    assert wav[:4] == b"RIFF"
    assert len(mp3) > 100


def test_range_header() -> None:
    assert parse_range_header("bytes=0-99", 1000) == (0, 99)
    assert parse_range_header("bytes=500-", 1000) == (500, 999)