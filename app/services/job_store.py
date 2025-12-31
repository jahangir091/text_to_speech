from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.schemas.jobs import JobCreateRequest, JobStatus


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


@dataclass
class JobRecord:
    id: str
    api_key_id: str
    status: JobStatus
    created_at: datetime
    updated_at: datetime
    progress: float
    error: str | None
    format: str
    voice: str
    language: str | None
    text: str
    text_length: int
    speed: float
    audio_path: str | None
    idempotency_key: str | None
    request_hash: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "api_key_id": self.api_key_id,
            "status": self.status,
            "created_at": _iso(self.created_at),
            "updated_at": _iso(self.updated_at),
            "progress": self.progress,
            "error": self.error,
            "format": self.format,
            "voice": self.voice,
            "language": self.language,
            "text_length": self.text_length,
            "speed": self.speed,
            "audio_path": self.audio_path,
            "idempotency_key": self.idempotency_key,
            "request_hash": self.request_hash,
        }


class JobStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    api_key_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    progress REAL NOT NULL DEFAULT 0,
                    error TEXT,
                    format TEXT NOT NULL,
                    voice TEXT NOT NULL,
                    language TEXT,
                    text TEXT NOT NULL,
                    text_length INTEGER NOT NULL,
                    speed REAL NOT NULL,
                    audio_path TEXT,
                    idempotency_key TEXT,
                    request_hash TEXT
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_jobs_key_status ON jobs(api_key_id, status)"
            )
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_idem ON jobs(api_key_id, idempotency_key)"
                " WHERE idempotency_key IS NOT NULL"
            )

    @staticmethod
    def _row(row: sqlite3.Row) -> JobRecord:
        return JobRecord(
            id=row["id"],
            api_key_id=row["api_key_id"],
            status=row["status"],  # type: ignore[arg-type]
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            progress=row["progress"],
            error=row["error"],
            format=row["format"],
            voice=row["voice"],
            language=row["language"],
            text=row["text"],
            text_length=row["text_length"],
            speed=row["speed"],
            audio_path=row["audio_path"],
            idempotency_key=row["idempotency_key"],
            request_hash=row["request_hash"],
        )

    def create_job(
        self,
        api_key_id: str,
        body: JobCreateRequest,
        idempotency_key: str | None,
        request_hash: str,
    ) -> tuple[JobRecord, bool]:
        now = _utcnow()
        job_id = str(uuid.uuid4())
        with self._connect() as conn:
            if idempotency_key:
                cur = conn.execute(
                    "SELECT * FROM jobs WHERE api_key_id = ? AND idempotency_key = ?",
                    (api_key_id, idempotency_key),
                )
                row = cur.fetchone()
                if row:
                    existing = self._row(row)
                    if existing.request_hash != request_hash:
                        raise ValueError("idempotency_key_reused")
                    return existing, False
            conn.execute(
                """
                INSERT INTO jobs (
                    id, api_key_id, status, created_at, updated_at, progress, error,
                    format, voice, language, text, text_length, speed, audio_path,
                    idempotency_key, request_hash
                ) VALUES (?, ?, 'queued', ?, ?, 0, NULL, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                (
                    job_id,
                    api_key_id,
                    _iso(now),
                    _iso(now),
                    body.format,
                    body.voice,
                    body.language,
                    body.text,
                    len(body.text),
                    body.speed,
                    idempotency_key,
                    request_hash,
                ),
            )
        return JobRecord(
            id=job_id,
            api_key_id=api_key_id,
            status="queued",
            created_at=now,
            updated_at=now,
            progress=0,
            error=None,
            format=body.format,
            voice=body.voice,
            language=body.language,
            text=body.text,
            text_length=len(body.text),
            speed=body.speed,
            audio_path=None,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
        ), True

    def get_job(self, job_id: str, api_key_id: str) -> JobRecord | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            return None
        rec = self._row(row)
        if rec.api_key_id != api_key_id:
            return None
        return rec

    def update_job(
        self,
        job_id: str,
        *,
        status: JobStatus | None = None,
        progress: float | None = None,
        error: str | None = None,
        audio_path: str | None = None,
    ) -> None:
        fields: list[str] = []
        values: list[Any] = []
        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if progress is not None:
            fields.append("progress = ?")
            values.append(progress)
        if error is not None:
            fields.append("error = ?")
            values.append(error)
        if audio_path is not None:
            fields.append("audio_path = ?")
            values.append(audio_path)
        fields.append("updated_at = ?")
        values.append(_iso(_utcnow()))
        values.append(job_id)
        sql = f"UPDATE jobs SET {', '.join(fields)} WHERE id = ?"
        with self._connect() as conn:
            conn.execute(sql, values)

    def list_jobs(
        self,
        api_key_id: str,
        status: JobStatus | None,
        limit: int,
        cursor: str | None,
    ) -> tuple[list[JobRecord], str | None]:
        limit = min(max(limit, 1), 100)
        query = "SELECT * FROM jobs WHERE api_key_id = ?"
        params: list[Any] = [api_key_id]
        if status:
            query += " AND status = ?"
            params.append(status)
        if cursor:
            query += " AND created_at < ?"
            params.append(cursor)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit + 1)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        recs = [self._row(r) for r in rows]
        next_cursor = None
        if len(recs) > limit:
            next_cursor = _iso(recs[limit - 1].created_at)
            recs = recs[:limit]
        return recs, next_cursor

    def claim_next_queued(self) -> JobRecord | None:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT * FROM jobs WHERE status = 'queued' ORDER BY created_at LIMIT 1"
            ).fetchone()
            if not row:
                conn.commit()
                return None
            job_id = row["id"]
            conn.execute(
                "UPDATE jobs SET status = 'running', updated_at = ? WHERE id = ?",
                (_iso(_utcnow()), job_id),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return self._row(row) if row else None

    def reset_running_to_queued(self) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE jobs SET status = 'queued', progress = 0, updated_at = ? WHERE status = 'running'",
                (_iso(_utcnow()),),
            )
            return cur.rowcount

    def delete_job(self, job_id: str, api_key_id: str) -> JobRecord | None:
        rec = self.get_job(job_id, api_key_id)
        if not rec:
            return None
        with self._connect() as conn:
            conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        return rec

    def purge_old(self, ttl_hours: int) -> int:
        cutoff = _utcnow() - timedelta(hours=ttl_hours)
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM jobs WHERE updated_at < ? AND status IN ('succeeded', 'failed')",
                (_iso(cutoff),),
            )
            return cur.rowcount

    @staticmethod
    def hash_request(body: JobCreateRequest) -> str:
        payload = body.model_dump(mode="json")
        return json.dumps(payload, sort_keys=True)