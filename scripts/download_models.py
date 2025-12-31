#!/usr/bin/env python3
"""Pre-download Kokoro model weights and voice packs from Hugging Face."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from huggingface_hub import hf_hub_download

from app.services.voices import VOICE_ROWS


def main() -> int:
    parser = argparse.ArgumentParser(description="Download Kokoro-82M assets")
    parser.add_argument("--repo-id", default="hexgrad/Kokoro-82M")
    args = parser.parse_args()
    repo = args.repo_id
    print(f"Downloading model files from {repo}...")
    hf_hub_download(repo_id=repo, filename="config.json")
    hf_hub_download(repo_id=repo, filename="kokoro-v1_0.pth")
    print("Downloading voices...")
    for voice_id, *_ in VOICE_ROWS:
        hf_hub_download(repo_id=repo, filename=f"voices/{voice_id}.pt")
        print(f"  {voice_id}")
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())