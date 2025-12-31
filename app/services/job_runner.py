from __future__ import annotations

import asyncio
import logging
import threading
import time
from pathlib import Path

import soundfile as sf

from app.services.audio import FORMAT_TO_SF, SAMPLE_RATE, encode_audio
from app.services.engine import FakeTTSEngine, SynthChunk, TTSEngine
from app.services.job_store import JobRecord, JobStore

logger = logging.getLogger(__name__)


class JobRunner:
    def __init__(
        self,
        store: JobStore,
        engine: TTSEngine | FakeTTSEngine,
        audio_dir: Path,
        ttl_hours: int,
    ) -> None:
        self.store = store
        self.engine = engine
        self.audio_dir = audio_dir
        self.ttl_hours = ttl_hours
        audio_dir.mkdir(parents=True, exist_ok=True)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="job-runner", daemon=True)

    def start(self) -> None:
        n = self.store.reset_running_to_queued()
        if n:
            logger.info("Reset %d interrupted jobs to queued", n)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.is_set():
            job = self.store.claim_next_queued()
            if not job:
                time.sleep(0.5)
                self._purge()
                continue
            try:
                self._run_job(job)
            except Exception:
                logger.exception("Job runner error for %s", job.id)

    def _purge(self) -> None:
        removed = self.store.purge_old(self.ttl_hours)
        if removed:
            logger.info("Purged %d old jobs", removed)

    def _run_job(self, job: JobRecord) -> None:
        fmt = job.format
        tmp_path = self.audio_dir / f"{job.id}.tmp"
        final_path = self.audio_dir / f"{job.id}.{fmt if fmt != 'pcm' else 'raw'}"
        chunks: list[SynthChunk] = []
        total_est = max(job.text_length, 1)
        processed = 0

        def cancel_check() -> bool:
            return self.engine.is_job_cancelled(job.id)

        try:
            if fmt == "pcm":
                with open(tmp_path, "wb") as out_f:
                    for ch in self.engine.synthesize_chunks(
                        job.text,
                        job.voice,
                        job.language,
                        job.speed,
                        priority="job",
                        cancel_check=cancel_check,
                    ):
                        out_f.write(encode_audio(ch.audio, "pcm"))
                        processed += len(ch.graphemes)
                        self.store.update_job(
                            job.id, progress=min(0.99, processed / total_est)
                        )
                        chunks.append(ch)
                tmp_path.rename(final_path)
            else:
                fformat, subtype = FORMAT_TO_SF[fmt]
                with sf.SoundFile(
                    tmp_path,
                    mode="w",
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    format=fformat,
                    subtype=subtype,
                ) as out_f:
                    for ch in self.engine.synthesize_chunks(
                        job.text,
                        job.voice,
                        job.language,
                        job.speed,
                        priority="job",
                        cancel_check=cancel_check,
                    ):
                        out_f.write(ch.audio)
                        processed += len(ch.graphemes)
                        self.store.update_job(
                            job.id, progress=min(0.99, processed / total_est)
                        )
                        chunks.append(ch)
                tmp_path.rename(final_path)

            if not chunks:
                raise RuntimeError("No audio generated")
            self.store.update_job(
                job.id,
                status="succeeded",
                progress=1.0,
                audio_path=str(final_path),
            )
        except Exception as exc:
            logger.exception("Job %s failed", job.id)
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            self.store.update_job(job.id, status="failed", error=str(exc))
        finally:
            self.engine.clear_job_cancel(job.id)

    async def run_cleanup_loop(self) -> None:
        while True:
            await asyncio.sleep(3600)
            await asyncio.to_thread(self._purge)