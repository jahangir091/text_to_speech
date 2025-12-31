#!/usr/bin/env python3
"""Print a new API key and its SHA-256 hash for TTS_API_KEY_HASHES."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import generate_api_key, hash_api_key


def main() -> int:
    key = generate_api_key()
    digest = hash_api_key(key)
    print("API key (store securely; shown once):")
    print(key)
    print()
    print("Add to .env:")
    print(f"TTS_API_KEY_HASHES={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())