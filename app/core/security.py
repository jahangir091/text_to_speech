from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Annotated

from fastapi import Depends, Header, Request

from app.core.config import Settings, get_settings
from app.core.errors import AppError


def hash_api_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def generate_api_key() -> str:
    return f"kok_{secrets.token_urlsafe(32)}"


def _extract_key(
    x_api_key: str | None,
    authorization: str | None,
) -> str | None:
    if x_api_key:
        return x_api_key.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def verify_api_key(key: str, settings: Settings) -> bool:
    digest = hash_api_key(key)
    hashes = settings.api_key_hashes
    if isinstance(hashes, str):
        hashes = [hashes] if hashes.strip() else []
    for stored in hashes:
        if hmac.compare_digest(digest, stored.strip().lower()):
            return True
    return False


async def require_api_key(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    x_api_key: Annotated[str | None, Header()] = None,
    authorization: Annotated[str | None, Header()] = None,
) -> str:
    if not settings.auth_enabled:
        request.state.api_key_id = "anonymous"
        return "anonymous"

    key = _extract_key(x_api_key, authorization)
    if not key or not verify_api_key(key, settings):
        raise AppError(401, "unauthorized", "Invalid or missing API key")
    key_id = hashlib.sha256(key.encode()).hexdigest()[:16]
    request.state.api_key_id = key_id
    return key_id


async def optional_api_key(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    x_api_key: Annotated[str | None, Header()] = None,
    authorization: Annotated[str | None, Header()] = None,
) -> str | None:
    if not settings.auth_enabled:
        return None
    key = _extract_key(x_api_key, authorization)
    if key and verify_api_key(key, settings):
        kid = hashlib.sha256(key.encode()).hexdigest()[:16]
        request.state.api_key_id = kid
        return kid
    return None