from __future__ import annotations

import json
import logging
import time
import uuid
from collections import defaultdict, deque
from threading import Lock

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("pm_tool.access")


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 15, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str, now: float | None = None) -> tuple[bool, int]:
        ts = time.monotonic() if now is None else now
        cutoff = ts - self.window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (ts - q[0])))
                return False, retry_after
            q.append(ts)
            return True, 0


_metrics_lock = Lock()
_requests_total = 0
_latency_ms_sum = 0.0
_requests_by_status: dict[int, int] = defaultdict(int)
_login_limiter = SlidingWindowRateLimiter(max_requests=15, window_seconds=60)


def render_prometheus_metrics() -> str:
    with _metrics_lock:
        total = _requests_total
        latency_sum = _latency_ms_sum
        by_status = dict(_requests_by_status)

    avg_ms = (latency_sum / total) if total else 0.0
    lines = [
        "# HELP pm_tool_http_requests_total Total HTTP requests processed",
        "# TYPE pm_tool_http_requests_total counter",
        f"pm_tool_http_requests_total {total}",
        "# HELP pm_tool_http_request_latency_ms_avg Average HTTP request latency in milliseconds",
        "# TYPE pm_tool_http_request_latency_ms_avg gauge",
        f"pm_tool_http_request_latency_ms_avg {avg_ms:.2f}",
        "# HELP pm_tool_http_requests_by_status Total HTTP requests partitioned by status code",
        "# TYPE pm_tool_http_requests_by_status counter",
    ]
    for code, count in sorted(by_status.items()):
        lines.append(f'pm_tool_http_requests_by_status{{status="{code}"}} {count}')
    return "\n".join(lines) + "\n"


class ObservabilityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path == "/api/auth/login" and request.method == "POST":
            client_ip = request.client.host if request.client else "unknown"
            allowed, retry_after = _login_limiter.allow(client_ip)
            if not allowed:
                return JSONResponse(
                    {"detail": "Too many login attempts. Please wait and retry."},
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                )

        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        with _metrics_lock:
            global _requests_total, _latency_ms_sum
            _requests_total += 1
            _latency_ms_sum += latency_ms
            _requests_by_status[response.status_code] += 1

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

        logger.info(
            json.dumps(
                {
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "latency_ms": latency_ms,
                }
            )
        )
        return response
