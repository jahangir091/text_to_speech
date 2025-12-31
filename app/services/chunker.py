from __future__ import annotations

import re

SENTENCE_RE = re.compile(r"(?<=[.!?。！？।])\s+|[\n\r]+")
CLAUSE_RE = re.compile(r"(?<=[,;:—，、])\s+")
WORD_RE = re.compile(r"\s+")

MAX_PHONEME_LEN = 510
DEFAULT_CHUNK_CHARS = 380


def split_paragraphs(text: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"\n+", text.strip()) if p.strip()]
    return parts or [text.strip()]


def split_sentences(segment: str) -> list[str]:
    pieces = SENTENCE_RE.split(segment.strip())
    return [p.strip() for p in pieces if p.strip()] or [segment.strip()]


def split_clauses(sentence: str) -> list[str]:
    pieces = CLAUSE_RE.split(sentence.strip())
    return [p.strip() for p in pieces if p.strip()] or [sentence.strip()]


def split_words(clause: str) -> list[str]:
    return [w for w in WORD_RE.split(clause.strip()) if w] or [clause.strip()]


def char_chunks(text: str, size: int = DEFAULT_CHUNK_CHARS) -> list[str]:
    text = text.strip()
    if not text:
        return []
    return [text[i : i + size] for i in range(0, len(text), size)]


def split_text_for_non_english(text: str, max_chars: int = DEFAULT_CHUNK_CHARS) -> list[str]:
    """Split text so Kokoro non-English path is less likely to hit 510-phoneme truncation."""
    chunks: list[str] = []
    for para in split_paragraphs(text):
        for sent in split_sentences(para):
            if len(sent) <= max_chars:
                chunks.append(sent)
                continue
            for clause in split_clauses(sent):
                if len(clause) <= max_chars:
                    chunks.append(clause)
                    continue
                words = split_words(clause)
                buf = ""
                for w in words:
                    candidate = f"{buf} {w}".strip() if buf else w
                    if len(candidate) <= max_chars:
                        buf = candidate
                    else:
                        if buf:
                            chunks.append(buf)
                        if len(w) <= max_chars:
                            buf = w
                        else:
                            chunks.extend(char_chunks(w, max_chars))
                            buf = ""
                if buf:
                    chunks.append(buf)
    return chunks


def shrink_by_phoneme_len(
    segments: list[str],
    phoneme_len,
    max_len: int = MAX_PHONEME_LEN,
) -> list[str]:
    """Subdivide segments until each segment's phoneme length is within max_len."""
    out: list[str] = []
    for seg in segments:
        plen = phoneme_len(seg)
        if plen <= max_len:
            out.append(seg)
            continue
        if len(seg) <= 40:
            out.append(seg[: max_len // 2])
            continue
        mid = len(seg) // 2
        left, right = seg[:mid].strip(), seg[mid:].strip()
        for part in (left, right):
            if part:
                out.extend(shrink_by_phoneme_len([part], phoneme_len, max_len))
    return out