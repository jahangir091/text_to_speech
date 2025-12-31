from __future__ import annotations

import time
from collections import defaultdict, deque
from threading import Lock

from app.core.errors import AppError


class RateLimiter:
    def __init__(self, requests_per_minute: int) -> None:
        self._limit = requests_per_minute
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key_id: str) -> None:
        if self._limit <= 0:
            return
        now = time.monotonic()
        window = 60.0
        with self._lock:
            q = self._buckets[key_id]
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= self._limit:
                retry = max(1, int(window - (now - q[0])))
                raise AppError(
                    429,
                    "rate_limited",
                    "Rate limit exceeded",
                    headers={"Retry-After": str(retry)},
                )
            q.append(now)


def rate_limit_dependency(limiter: RateLimiter):
    from fastapi import Request

    async def _dep(request: Request, key_id: str) -> None:
        limiter.check(key_id)

    return _dep