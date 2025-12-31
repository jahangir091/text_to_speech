from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Callable, Generator, Iterator
from dataclasses import dataclass, field
from typing import Literal, TypeAlias

import numpy as np
import torch

from app.core.config import Settings
from app.core.errors import AppError
from app.core.metrics import AUDIO_SECONDS, MODEL_READY, QUEUE_DEPTH, track_synthesis
from app.services import chunker
from app.services.audio import SAMPLE_RATE
from app.services.voices import language_available, resolve_voice_and_language

logger = logging.getLogger(__name__)

Priority = Literal["interactive", "job"]


@dataclass
class SynthChunk:
    graphemes: str
    phonemes: str
    audio: np.ndarray
    words: list[dict[str, float | str]] = field(default_factory=list)


@dataclass
class _QueueItem:
    priority: int
    seq: int
    fn: Callable[[], SynthChunk]
    done: threading.Event = field(default_factory=threading.Event)
    result: SynthChunk | None = None
    error: BaseException | None = None


class TTSEngine:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model = None
        self._pipelines: dict[str, object] = {}
        self._ready = False
        self._lock = threading.Lock()
        self._q: queue.PriorityQueue[_QueueItem] = queue.PriorityQueue(
            maxsize=settings.queue_max_size
        )
        self._seq = 0
        self._worker = threading.Thread(target=self._worker_loop, name="tts-inference", daemon=True)
        self._worker.start()
        self._cancelled_jobs: set[str] = set()

    @property
    def ready(self) -> bool:
        return self._ready

    @property
    def sample_rate(self) -> int:
        return SAMPLE_RATE

    def startup(self) -> None:
        from kokoro import KModel, KPipeline

        device = self._settings.device
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info("Loading KModel on %s", device)
        self._model = KModel(repo_id=self._settings.repo_id)
        self._model = self._model.to(device).eval()
        lang = self._settings.preload_lang
        self._get_pipeline(lang, KPipeline)
        self._pipelines[lang].load_voice(self._settings.preload_voice)  # type: ignore[union-attr]
        self._ready = True
        MODEL_READY.set(1)
        logger.info("Model ready")

    def shutdown(self) -> None:
        self._ready = False
        MODEL_READY.set(0)

    def _get_pipeline(self, lang_code: str, KPipeline: type) -> object:
        with self._lock:
            if lang_code not in self._pipelines:
                ok, msg = language_available(lang_code)
                if not ok:
                    raise AppError(422, "language_unavailable", msg or "Language unavailable")
                self._pipelines[lang_code] = KPipeline(
                    lang_code=lang_code,
                    repo_id=self._settings.repo_id,
                    model=self._model,
                )
            return self._pipelines[lang_code]

    def _next_seq(self) -> int:
        with self._lock:
            self._seq += 1
            return self._seq

    def _enqueue(self, priority: Priority, fn: Callable[[], SynthChunk]) -> SynthChunk:
        if not self._ready:
            raise AppError(503, "not_ready", "Model is not ready", headers={"Retry-After": "5"})
        prio = 0 if priority == "interactive" else 1
        item = _QueueItem(priority=prio, seq=self._next_seq(), fn=fn)
        try:
            self._q.put(item, block=False)
        except queue.Full:
            raise AppError(503, "queue_full", "Inference queue is full", headers={"Retry-After": "10"})
        QUEUE_DEPTH.set(self._q.qsize())
        if not item.done.wait(timeout=600):
            raise AppError(504, "synthesis_timeout", "Synthesis timed out")
        QUEUE_DEPTH.set(self._q.qsize())
        if item.error:
            if isinstance(item.error, AppError):
                raise item.error
            raise AppError(500, "synthesis_failed", str(item.error))
        assert item.result is not None
        return item.result

    def _worker_loop(self) -> None:
        while True:
            item = self._q.get()
            try:
                item.result = item.fn()
            except BaseException as e:  # noqa: BLE001
                item.error = e
            finally:
                item.done.set()
                self._q.task_done()

    def _words_from_tokens(self, tokens) -> list[dict[str, float | str]]:
        words: list[dict[str, float | str]] = []
        if not tokens:
            return words
        for t in tokens:
            if t.phonemes and getattr(t, "start_ts", None) is not None:
                words.append(
                    {
                        "text": t.text,
                        "start": float(t.start_ts),
                        "end": float(getattr(t, "end_ts", t.start_ts)),
                    }
                )
        return words

    def _phoneme_len(self, pipeline, text: str) -> int:
        if pipeline.lang_code in "ab":  # type: ignore[attr-defined]
            _, tokens = pipeline.g2p(text)  # type: ignore[attr-defined]
            return len(pipeline.tokens_to_ps(tokens))  # type: ignore[attr-defined]
        ps, _ = pipeline.g2p(text)  # type: ignore[attr-defined]
        return len(ps or "")

    def _iter_results(
        self,
        text: str,
        voice: str,
        lang_code: str,
        speed: float,
        priority: Priority,
        cancel_check: Callable[[], bool] | None = None,
    ) -> Iterator[SynthChunk]:
        from kokoro import KPipeline

        pipeline = self._get_pipeline(lang_code, KPipeline)
        voice_resolved, lang_resolved = resolve_voice_and_language(voice, lang_code)
        if lang_resolved != lang_code:
            raise AppError(422, "language_mismatch", "Voice/language mismatch")

        mode = "job" if priority == "job" else "sync"

        if lang_code in "ab":
            gen = pipeline(text, voice=voice_resolved, speed=speed, split_pattern=r"\n+")  # type: ignore[operator]
        else:
            segments = chunker.split_text_for_non_english(text)

            def plen(seg: str) -> int:
                return self._phoneme_len(pipeline, seg)

            segments = chunker.shrink_by_phoneme_len(segments, plen)
            texts = segments if segments else [text]

            def multi_gen() -> Generator:
                for t in texts:
                    yield from pipeline(  # type: ignore[operator]
                        t,
                        voice=voice_resolved,
                        speed=speed,
                        split_pattern=None,
                    )

            gen = multi_gen()

        gen_iter = iter(gen)

        def step() -> SynthChunk:
            with track_synthesis(mode):
                if cancel_check and cancel_check():
                    raise AppError(409, "cancelled", "Synthesis cancelled")
                try:
                    result = next(gen_iter)
                except StopIteration as e:
                    raise AppError(422, "no_audio", "No audio generated") from e
                audio_t = result.audio
                if audio_t is None:
                    raise AppError(422, "no_audio", "Empty audio chunk")
                audio = audio_t.detach().cpu().numpy().astype(np.float32)
                AUDIO_SECONDS.labels(mode=mode).inc(len(audio) / SAMPLE_RATE)
                words = self._words_from_tokens(result.tokens)
                return SynthChunk(
                    graphemes=result.graphemes,
                    phonemes=result.phonemes,
                    audio=audio,
                    words=words,
                )

        while True:
            if cancel_check and cancel_check():
                break
            try:
                chunk = self._enqueue(priority, step)
            except AppError as e:
                if e.code == "no_audio":
                    break
                raise
            yield chunk

    def synthesize_chunks(
        self,
        text: str,
        voice: str,
        language: str | None,
        speed: float,
        *,
        priority: Priority = "interactive",
        cancel_check: Callable[[], bool] | None = None,
    ) -> Iterator[SynthChunk]:
        voice_norm, lang_code = resolve_voice_and_language(voice, language)
        ok, msg = language_available(lang_code)
        if not ok:
            raise AppError(422, "language_unavailable", msg or "Language unavailable")
        yield from self._iter_results(
            text, voice_norm, lang_code, speed, priority, cancel_check=cancel_check
        )

    def phonemes_only(
        self, text: str, voice: str, language: str | None, speed: float
    ) -> list[dict[str, str]]:
        _ = speed
        return self._phonemes_quiet(text, voice, language)

    def _phonemes_quiet(
        self, text: str, voice: str, language: str | None
    ) -> list[dict[str, str]]:
        from kokoro import KPipeline

        voice_norm, lang_code = resolve_voice_and_language(voice, language)
        ok, msg = language_available(lang_code)
        if not ok:
            raise AppError(422, "language_unavailable", msg or "Language unavailable")
        pipeline = KPipeline(
            lang_code=lang_code,
            repo_id=self._settings.repo_id,
            model=False,
        )
        out: list[dict[str, str]] = []
        if lang_code in "ab":
            segments = [text]
            split_pattern = r"\n+"
        else:
            segments = chunker.split_text_for_non_english(text) or [text]
            split_pattern = None
        for segment in segments:
            for graphemes, phonemes, _ in pipeline(
                segment,
                voice=voice_norm,
                split_pattern=split_pattern,
            ):
                if phonemes:
                    out.append({"graphemes": graphemes, "phonemes": phonemes})
        return out

    def combine_chunks(self, chunks: list[SynthChunk]) -> np.ndarray:
        if not chunks:
            raise AppError(422, "no_audio", "No audio generated")
        arrays = [c.audio for c in chunks]
        return arrays[0] if len(arrays) == 1 else np.concatenate(arrays)

    def register_job_cancel(self, job_id: str) -> None:
        self._cancelled_jobs.add(job_id)

    def clear_job_cancel(self, job_id: str) -> None:
        self._cancelled_jobs.discard(job_id)

    def is_job_cancelled(self, job_id: str) -> bool:
        return job_id in self._cancelled_jobs


class FakeTTSEngine:
    """Test double that avoids loading Kokoro."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._ready = True
        self._cancelled: set[str] = set()
        MODEL_READY.set(1)

    @property
    def ready(self) -> bool:
        return self._ready

    @property
    def sample_rate(self) -> int:
        return SAMPLE_RATE

    def startup(self) -> None:
        self._ready = True

    def shutdown(self) -> None:
        self._ready = False

    def synthesize_chunks(
        self,
        text: str,
        voice: str,
        language: str | None,
        speed: float,
        *,
        priority: Priority = "interactive",
        cancel_check: Callable[[], bool] | None = None,
    ) -> Iterator[SynthChunk]:
        resolve_voice_and_language(voice, language)
        t = np.linspace(0, 0.1, int(SAMPLE_RATE * 0.1), dtype=np.float32)
        wave = (0.2 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        yield SynthChunk(
            graphemes=text[:80],
            phonemes="test",
            audio=wave,
            words=[{"text": "test", "start": 0.0, "end": 0.05}],
        )

    def phonemes_only(
        self, text: str, voice: str, language: str | None, speed: float
    ) -> list[dict[str, str]]:
        resolve_voice_and_language(voice, language)
        return [{"graphemes": text[:50], "phonemes": "t ɛ s t"}]

    def combine_chunks(self, chunks: list[SynthChunk]) -> np.ndarray:
        return chunks[0].audio if chunks else np.zeros(1, dtype=np.float32)

    def register_job_cancel(self, job_id: str) -> None:
        self._cancelled.add(job_id)

    def clear_job_cancel(self, job_id: str) -> None:
        self._cancelled.discard(job_id)

    def is_job_cancelled(self, job_id: str) -> bool:
        return job_id in self._cancelled


EngineType: TypeAlias = TTSEngine | FakeTTSEngine