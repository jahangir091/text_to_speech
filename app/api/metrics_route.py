from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response

from app.api.deps import get_app_state
from app.core.errors import AppError
from app.core.metrics import metrics_payload
from app.core.security import optional_api_key
from app.state import AppState

router = APIRouter(tags=["metrics"])


@router.get("/metrics", operation_id="prometheusMetrics")
def metrics(
    request: Request,
    state: Annotated[AppState, Depends(get_app_state)],
    key: Annotated[str | None, Depends(optional_api_key)],
) -> Response:
    if not state.settings.metrics_public and key is None:
        raise AppError(401, "unauthorized", "API key required for metrics")
    return Response(content=metrics_payload(), media_type="text/plain; version=0.0.4")