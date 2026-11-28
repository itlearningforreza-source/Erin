"""In-process rate limiting (LEAN: simplest sufficient; not a distributed gateway).

Per-client fixed-window counter. Single-process (modular monolith); in a
multi-replica deployment put rate limiting at a gateway instead. Honest `429`.
Sensitive/heavy paths get a lower limit. Not infinite-retry; no data loss.

Reads `RATE_LIMIT_DEFAULT`, `RATE_LIMIT_BURST`, `RATE_LIMIT_HEAVY` (per window).
No secrets; no PII stored beyond client host in a bounded map.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# Per-minute windows.
WINDOW_SECONDS = 60.0

EXEMPT_PREFIXES = (
    "/health", "/health/live", "/api/docs", "/api/redoc", "/api/openapi.json", "/openapi.json",
)
# Heavier endpoints -> lower limit.
HEAVY_SUFFIXES = ("/valuation/dcf", "/quotes/", "/history")


def _limit_for(path: str, default: int, heavy: int) -> int:
    p = path.lower()
    if any(p.endswith(s) or s in p for s in HEAVY_SUFFIXES):
        return max(1, heavy)
    return max(1, default)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, default_limit: int, burst_limit: int, heavy_limit: int) -> None:
        super().__init__(app)
        self.default_limit = default_limit
        self.burst_limit = burst_limit
        self.heavy_limit = heavy_limit
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if any(path.startswith(p) for p in EXEMPT_PREFIXES):
            return await call_next(request)

        client = request.client.host if request.client else "unknown"
        key = f"{client}:{path}"
        now = time.monotonic()
        # burst applies to total in-window; default/heavy cap per route
        limit = _limit_for(path, self.default_limit, self.heavy_limit)

        with self._lock:
            dq = self._hits[key]
            while dq and now - dq[0] > WINDOW_SECONDS:
                dq.popleft()
            # simple burst guard against immediate hammering
            if len(dq) >= self.burst_limit or len(dq) >= limit:
                retry_after = int(WINDOW_SECONDS - (now - dq[0])) if dq else int(WINDOW_SECONDS)
                return JSONResponse(
                    status_code=429,
                    content={"detail": "rate limit exceeded", "limit_per_minute": limit},
                    headers={"Retry-After": str(max(1, retry_after))},
                )
            dq.append(now)
            # bound memory
            if len(self._hits) > 100_000:
                self._hits.pop(next(iter(self._hits)))

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        return response
