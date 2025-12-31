from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.deps import get_engine
from app.services.engine import EngineType

router = APIRouter(tags=["health"])


@router.get("/health/live", operation_id="healthLive")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready", operation_id="healthReady")
def readiness(engine: Annotated[EngineType, Depends(get_engine)], response: Response) -> dict[str, str]:
    if not engine.ready:
        response.status_code = 503
        return {"status": "loading"}
    return {"status": "ready"}