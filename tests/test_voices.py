from __future__ import annotations

import pytest

from app.services.voices import parse_voice_blend, resolve_voice_and_language


def test_rejects_pt_path_injection() -> None:
    with pytest.raises(ValueError, match="Invalid voice"):
        parse_voice_blend("af_heart.pt")


def test_voice_blend_same_language() -> None:
    v = parse_voice_blend("af_heart,af_bella")
    assert v == "af_heart,af_bella"


def test_voice_blend_language_mismatch() -> None:
    with pytest.raises(ValueError, match="same language"):
        parse_voice_blend("af_heart,bf_alice")


def test_resolve_infers_language() -> None:
    voice, lang = resolve_voice_and_language("af_heart", None)
    assert lang == "a"
    assert voice == "af_heart"