from __future__ import annotations

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import catalog, health, jobs, metrics_route, openai, speech
from app.core.config import get_settings
from app.core.errors import (
    AppError,
    app_error_handler,
    http_exception_handler,
    validation_exception_handler,
)
from app.core.logging import setup_logging
from app.core.metrics import REQUESTS
from app.core.rate_limit import RateLimiter
from app.services.engine import FakeTTSEngine, TTSEngine
from app.services.job_runner import JobRunner
from app.services.job_store import JobStore
from app.state import AppState

logger = logging.getLogger(__name__)


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_bytes: int) -> None:
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next):
        if request.method in ("POST", "PUT", "PATCH"):
            cl = request.headers.get("content-length")
            if cl and int(cl) > self.max_bytes:
                raise AppError(413, "body_too_large", "Request body too large")
        return await call_next(request)


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        path = request.scope.get("path", "")
        if path not in ("/metrics", "/health/live", "/health/ready"):
            REQUESTS.labels(
                method=request.method,
                path=path,
                status=str(response.status_code),
            ).inc()
        logger.info(
            "request",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "method": request.method,
                "path": path,
                "status": response.status_code,
                "duration_ms": int((time.perf_counter() - start) * 1000),
            },
        )
        return response


def create_app(*, use_fake_engine: bool | None = None) -> FastAPI:
    setup_logging()
    settings = get_settings()
    if use_fake_engine is None:
        use_fake_engine = os.getenv("TTS_USE_FAKE_ENGINE", "").lower() in ("1", "true", "yes")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine: TTSEngine | FakeTTSEngine
        if use_fake_engine:
            engine = FakeTTSEngine(settings)
            engine.startup()
        else:
            engine = TTSEngine(settings)
            import asyncio

            await asyncio.to_thread(engine.startup)
        store = JobStore(settings.jobs_db_path)
        runner = JobRunner(store, engine, settings.jobs_audio_dir, settings.jobs_ttl_hours)  # type: ignore[arg-type]
        runner.start()
        ctx = AppState(
            settings=settings,
            engine=engine,
            job_store=store,
            job_runner=runner,
            rate_limiter=RateLimiter(settings.rate_limit_per_minute),
            use_fake_engine=use_fake_engine,
        )
        app.state.ctx = ctx
        yield
        engine.shutdown()
        if runner:
            runner.stop()

    app = FastAPI(
        title="Kokoro TTS API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.enable_docs else None,
        redoc_url="/redoc" if settings.enable_docs else None,
        openapi_url="/openapi.json" if settings.enable_docs else None,
    )

    app.add_middleware(MetricsMiddleware)
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(RequestIdMiddleware)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)

    app.include_router(health.router)
    app.include_router(metrics_route.router)
    app.include_router(catalog.router)
    app.include_router(speech.router)
    app.include_router(jobs.router)
    app.include_router(openai.router)

    return app


app = create_app()