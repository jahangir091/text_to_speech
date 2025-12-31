from __future__ import annotations

from app.services.chunker import shrink_by_phoneme_len, split_text_for_non_english


def test_split_non_english_sentences() -> None:
    text = "Hola mundo. " * 50
    chunks = split_text_for_non_english(text)
    assert len(chunks) > 1
    assert all(len(c) <= 400 for c in chunks)


def test_shrink_by_phoneme_len() -> None:
    segments = ["a" * 200]

    def plen(s: str) -> int:
        return len(s) * 3

    out = shrink_by_phoneme_len(segments, plen, max_len=510)
    assert len(out) >= 2
    assert all(plen(s) <= 510 or len(s) < 200 for s in out)