from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, Response

from app.api.deps import (
    authenticated,
    get_app_state,
    get_engine,
    get_job_store,
    validate_speech_input,
)
from app.core.errors import AppError
from app.schemas.jobs import JobCreateRequest, JobListResponse, JobOut, JobStatus
from app.services.audio import MIME_TYPES, content_range, parse_range_header
from app.services.engine import EngineType
from app.services.job_store import JobRecord, JobStore
from app.state import AppState

router = APIRouter(prefix="/v1", tags=["jobs"])


def _job_out(rec: JobRecord, request: Request) -> JobOut:
    audio_url = None
    if rec.status == "succeeded":
        audio_url = str(request.url_for("get_job_audio", job_id=rec.id))
    return JobOut(
        id=rec.id,
        status=rec.status,
        created_at=rec.created_at.isoformat(),
        updated_at=rec.updated_at.isoformat(),
        progress=rec.progress,
        error=rec.error,
        format=rec.format,  # type: ignore[arg-type]
        voice=rec.voice,
        language=rec.language,
        text_length=rec.text_length,
        audio_url=audio_url,
    )


@router.post("/jobs", operation_id="createJob", status_code=202, response_model=JobOut)
def create_job(
    body: JobCreateRequest,
    request: Request,
    response: Response,
    key_id: Annotated[str, Depends(authenticated)],
    state: Annotated[AppState, Depends(get_app_state)],
    store: Annotated[JobStore, Depends(get_job_store)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JobOut:
    validate_speech_input(body.text, body.voice, body.language, state.settings.job_max_chars)
    req_hash = store.hash_request(body)
    try:
        rec, created = store.create_job(key_id, body, idempotency_key, req_hash)
    except ValueError as e:
        if str(e) == "idempotency_key_reused":
            raise AppError(422, "idempotency_conflict", "Idempotency-Key reused with different body") from e
        raise
    out = _job_out(rec, request)
    response.headers["Location"] = str(request.url_for("get_job", job_id=rec.id))
    if created:
        response.status_code = 202
    else:
        response.status_code = 200
    return out


@router.get("/jobs", operation_id="listJobs", response_model=JobListResponse)
def list_jobs(
    request: Request,
    key_id: Annotated[str, Depends(authenticated)],
    store: Annotated[JobStore, Depends(get_job_store)],
    status: JobStatus | None = None,
    limit: int = 20,
    cursor: str | None = None,
) -> JobListResponse:
    recs, next_cursor = store.list_jobs(key_id, status, limit, cursor)
    return JobListResponse(
        jobs=[_job_out(r, request) for r in recs],
        next_cursor=next_cursor,
    )


@router.get("/jobs/{job_id}", operation_id="getJob", response_model=JobOut)
def get_job(
    job_id: str,
    request: Request,
    key_id: Annotated[str, Depends(authenticated)],
    store: Annotated[JobStore, Depends(get_job_store)],
) -> JobOut:
    rec = store.get_job(job_id, key_id)
    if not rec:
        raise AppError(404, "not_found", "Job not found")
    return _job_out(rec, request)


@router.get("/jobs/{job_id}/audio", operation_id="getJobAudio")
def get_job_audio(
    job_id: str,
    request: Request,
    key_id: Annotated[str, Depends(authenticated)],
    store: Annotated[JobStore, Depends(get_job_store)],
    engine: Annotated[EngineType, Depends(get_engine)],
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> Response:
    rec = store.get_job(job_id, key_id)
    if not rec:
        raise AppError(404, "not_found", "Job not found")
    if rec.status != "succeeded" or not rec.audio_path:
        raise AppError(409, "not_ready", "Job audio is not ready")
    from pathlib import Path

    path = rec.audio_path

    file_path = Path(path)
    if not file_path.is_file():
        raise AppError(404, "not_found", "Audio file missing")
    data = file_path.read_bytes()
    total = len(data)
    media_type = MIME_TYPES.get(rec.format, "application/octet-stream")
    rng = parse_range_header(range_header, total)
    if rng:
        start, end = rng
        chunk = data[start : end + 1]
        return Response(
            content=chunk,
            status_code=206,
            media_type=media_type,
            headers={
                "Content-Range": content_range(start, end, total),
                "Accept-Ranges": "bytes",
                "Content-Length": str(len(chunk)),
            },
        )
    return Response(content=data, media_type=media_type, headers={"Accept-Ranges": "bytes"})


@router.delete("/jobs/{job_id}", operation_id="deleteJob", status_code=204)
def delete_job(
    job_id: str,
    key_id: Annotated[str, Depends(authenticated)],
    store: Annotated[JobStore, Depends(get_job_store)],
    engine: Annotated[EngineType, Depends(get_engine)],
    state: Annotated[AppState, Depends(get_app_state)],
) -> Response:
    rec = store.delete_job(job_id, key_id)
    if not rec:
        raise AppError(404, "not_found", "Job not found")
    if rec.status in ("queued", "running"):
        engine.register_job_cancel(job_id)
    if rec.audio_path:
        from pathlib import Path

        Path(rec.audio_path).unlink(missing_ok=True)
    return Response(status_code=204)