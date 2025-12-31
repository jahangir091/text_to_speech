"""Generate speech with hexgrad/Kokoro-82M (via kokoro pip package)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import soundfile as sf
from kokoro import KPipeline


def main() -> int:
    parser = argparse.ArgumentParser(description="Kokoro-82M text-to-speech")
    parser.add_argument(
        "--text",
        default=(
            "Kokoro is an open-weight text-to-speech model with 82 million parameters. "
            "Despite its lightweight architecture, it delivers comparable quality to larger models."
        ),
        help="Text to synthesize",
    )
    parser.add_argument(
        "--voice",
        default="af_heart",
        help="Voice id (e.g. af_heart for American English)",
    )
    parser.add_argument(
        "--lang",
        default="a",
        help="Language code: a=American English (see Kokoro docs for others)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("output.wav"),
        help="Output WAV path (24 kHz)",
    )
    args = parser.parse_args()

    print(f"Loading pipeline (lang={args.lang!r}) — first run downloads weights from Hugging Face...")
    pipeline = KPipeline(lang_code=args.lang)

    print(f"Synthesizing with voice={args.voice!r}...")
    chunks: list = []
    for i, (graphemes, phonemes, audio) in enumerate(pipeline(args.text, voice=args.voice)):
        print(f"  chunk {i}: {graphemes[:80]}{'...' if len(graphemes) > 80 else ''}")
        chunks.append(audio)

    if not chunks:
        print("No audio generated.", file=sys.stderr)
        return 1

    import numpy as np

    combined = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(args.out), combined, 24000)
    duration_s = len(combined) / 24000
    print(f"Wrote {args.out.resolve()} ({duration_s:.1f}s @ 24 kHz)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())