from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

Gender = Literal["female", "male"]

LANG_ALIASES: dict[str, str] = {
    "en-us": "a",
    "en-gb": "b",
    "es": "e",
    "fr-fr": "f",
    "fr": "f",
    "hi": "h",
    "it": "i",
    "pt-br": "p",
    "pt": "p",
    "ja": "j",
    "zh": "z",
    "a": "a",
    "b": "b",
    "e": "e",
    "f": "f",
    "h": "h",
    "i": "i",
    "p": "p",
    "j": "j",
    "z": "z",
}

LANGUAGES: dict[str, dict[str, object]] = {
    "a": {"code": "a", "name": "American English", "aliases": ["en-us"], "supports_timestamps": True},
    "b": {"code": "b", "name": "British English", "aliases": ["en-gb"], "supports_timestamps": True},
    "e": {"code": "e", "name": "Spanish", "aliases": ["es"], "supports_timestamps": False},
    "f": {"code": "f", "name": "French", "aliases": ["fr-fr", "fr"], "supports_timestamps": False},
    "h": {"code": "h", "name": "Hindi", "aliases": ["hi"], "supports_timestamps": False},
    "i": {"code": "i", "name": "Italian", "aliases": ["it"], "supports_timestamps": False},
    "p": {"code": "p", "name": "Portuguese (Brazil)", "aliases": ["pt-br", "pt"], "supports_timestamps": False},
    "j": {"code": "j", "name": "Japanese", "aliases": ["ja"], "supports_timestamps": False, "extra": "misaki[ja]"},
    "z": {"code": "z", "name": "Mandarin Chinese", "aliases": ["zh"], "supports_timestamps": False, "extra": "misaki[zh]"},
}

OPENAI_VOICE_MAP: dict[str, str] = {
    "alloy": "af_alloy",
    "echo": "am_echo",
    "fable": "bm_fable",
    "onyx": "am_onyx",
    "nova": "af_nova",
    "shimmer": "af_sky",
}

VOICE_ROWS: list[tuple[str, str, Gender, str]] = [
    ("af_alloy", "a", "female", "Alloy"),
    ("af_aoede", "a", "female", "Aoede"),
    ("af_bella", "a", "female", "Bella"),
    ("af_heart", "a", "female", "Heart"),
    ("af_jessica", "a", "female", "Jessica"),
    ("af_kore", "a", "female", "Kore"),
    ("af_nicole", "a", "female", "Nicole"),
    ("af_nova", "a", "female", "Nova"),
    ("af_river", "a", "female", "River"),
    ("af_sarah", "a", "female", "Sarah"),
    ("af_sky", "a", "female", "Sky"),
    ("am_adam", "a", "male", "Adam"),
    ("am_echo", "a", "male", "Echo"),
    ("am_eric", "a", "male", "Eric"),
    ("am_fenrir", "a", "male", "Fenrir"),
    ("am_liam", "a", "male", "Liam"),
    ("am_michael", "a", "male", "Michael"),
    ("am_onyx", "a", "male", "Onyx"),
    ("am_puck", "a", "male", "Puck"),
    ("am_santa", "a", "male", "Santa"),
    ("bf_alice", "b", "female", "Alice"),
    ("bf_emma", "b", "female", "Emma"),
    ("bf_isabella", "b", "female", "Isabella"),
    ("bf_lily", "b", "female", "Lily"),
    ("bm_daniel", "b", "male", "Daniel"),
    ("bm_fable", "b", "male", "Fable"),
    ("bm_george", "b", "male", "George"),
    ("bm_lewis", "b", "male", "Lewis"),
    ("ef_dora", "e", "female", "Dora"),
    ("em_alex", "e", "male", "Alex"),
    ("em_santa", "e", "male", "Santa"),
    ("ff_siwis", "f", "female", "Siwis"),
    ("hf_alpha", "h", "female", "Alpha"),
    ("hf_beta", "h", "female", "Beta"),
    ("hm_omega", "h", "male", "Omega"),
    ("hm_psi", "h", "male", "Psi"),
    ("if_sara", "i", "female", "Sara"),
    ("im_nicola", "i", "male", "Nicola"),
    ("jf_alpha", "j", "female", "Alpha"),
    ("jf_gongitsune", "j", "female", "Gongitsune"),
    ("jf_nezumi", "j", "female", "Nezumi"),
    ("jf_tebukuro", "j", "female", "Tebukuro"),
    ("jm_kumo", "j", "male", "Kumo"),
    ("pf_dora", "p", "female", "Dora"),
    ("pm_alex", "p", "male", "Alex"),
    ("pm_santa", "p", "male", "Santa"),
    ("zf_xiaobei", "z", "female", "Xiaobei"),
    ("zf_xiaoni", "z", "female", "Xiaoni"),
    ("zf_xiaoxiao", "z", "female", "Xiaoxiao"),
    ("zf_xiaoyi", "z", "female", "Xiaoyi"),
    ("zm_yunjian", "z", "male", "Yunjian"),
    ("zm_yunxi", "z", "male", "Yunxi"),
    ("zm_yunxia", "z", "male", "Yunxia"),
    ("zm_yunyang", "z", "male", "Yunyang"),
]

_VOICE_ID_RE = re.compile(r"^[a-z]{2}_[a-z0-9]+$")


@dataclass(frozen=True)
class VoiceInfo:
    id: str
    language_code: str
    gender: Gender
    display_name: str

    @property
    def language(self) -> dict[str, object]:
        return LANGUAGES[self.language_code]


@lru_cache(maxsize=1)
def voice_catalog() -> dict[str, VoiceInfo]:
    return {
        vid: VoiceInfo(id=vid, language_code=lang, gender=gender, display_name=name)
        for vid, lang, gender, name in VOICE_ROWS
    }


def normalize_language(lang: str | None) -> str | None:
    if lang is None:
        return None
    key = lang.lower().strip()
    if key not in LANG_ALIASES:
        raise ValueError(f"Unknown language code: {lang}")
    return LANG_ALIASES[key]


def voice_lang_code(voice_id: str) -> str:
    return voice_id[:1] if len(voice_id) >= 2 else ""


def parse_voice_blend(voice: str, max_voices: int = 4) -> str:
    voice = voice.strip()
    if ".pt" in voice.lower() or "/" in voice or "\\" in voice:
        raise ValueError("Invalid voice id")
    parts = [p.strip() for p in voice.split(",") if p.strip()]
    if not parts or len(parts) > max_voices:
        raise ValueError(f"Voice must contain 1 to {max_voices} ids")
    catalog = voice_catalog()
    langs: set[str] = set()
    for p in parts:
        if not _VOICE_ID_RE.match(p):
            raise ValueError(f"Invalid voice id format: {p}")
        if p not in catalog:
            raise ValueError(f"Unknown voice: {p}")
        langs.add(catalog[p].language_code)
    if len(langs) > 1:
        raise ValueError("Blended voices must share the same language")
    return ",".join(parts)


def resolve_voice_and_language(voice: str, language: str | None) -> tuple[str, str]:
    voice_norm = parse_voice_blend(voice)
    primary = voice_norm.split(",")[0]
    inferred = voice_catalog()[primary].language_code
    if language is not None:
        lang_code = normalize_language(language)
        assert lang_code is not None
        if lang_code != inferred:
            raise ValueError(f"Language {language} does not match voice language")
        return voice_norm, lang_code
    return voice_norm, inferred


def language_available(lang_code: str) -> tuple[bool, str | None]:
    if lang_code in ("j", "z"):
        extra = LANGUAGES[lang_code].get("extra", "")
        try:
            if lang_code == "j":
                from misaki import ja  # noqa: F401
            else:
                from misaki import zh  # noqa: F401
        except ImportError:
            return False, f"Install {extra} to use this language"
    return True, None


def list_voices(language: str | None = None, gender: str | None = None) -> list[VoiceInfo]:
    catalog = voice_catalog()
    items = list(catalog.values())
    if language:
        lang_code = normalize_language(language)
        items = [v for v in items if v.language_code == lang_code]
    if gender:
        g = gender.lower()
        if g not in ("female", "male"):
            raise ValueError("gender must be female or male")
        items = [v for v in items if v.gender == g]
    return sorted(items, key=lambda v: v.id)