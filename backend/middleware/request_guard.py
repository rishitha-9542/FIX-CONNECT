"""
FIXCONNECT - Request Security Guard, Correlation IDs, and Rate Limiting Middleware
Provides thread-safe sliding-window rate limiting, X-Request-ID propagation,
response latency telemetry, Content-Security-Policy, and API cache-control headers.
"""

from collections import defaultdict, deque
import os
import re
import threading
import time
import uuid
from flask import g, request
from backend.utils.response import api_error


_SAFE_REQUEST_ID_RE = re.compile(r'^[A-Za-z0-9._-]{8,64}$')


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit_override: int | None = None) -> tuple[bool, int, int]:
        """Returns (allowed, remaining, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        limit = limit_override if limit_override is not None else self.max_requests

        with self._lock:
            q = self._buckets[key]
            while q and q[0] <= cutoff:
                q.popleft()

            if len(q) >= limit:
                retry_after = max(1, int(self.window_seconds - (now - q[0])))
                return False, 0, retry_after

            q.append(now)
            remaining = max(0, limit - len(q))
            return True, remaining, 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


api_rate_limiter = SlidingWindowRateLimiter(
    max_requests=int(os.getenv('API_RATE_LIMIT_PER_MINUTE', '120')),
    window_seconds=60,
)


def _client_identifier() -> str:
    forwarded = request.headers.get('X-Forwarded-For', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.remote_addr or '127.0.0.1'


def register_request_guard(app) -> None:
    """Binds correlation ID, latency timing, CSP/cache headers, and rate limits."""

    @app.before_request
    def _before_request_guard():
        g._request_started_at = time.perf_counter()
        raw_req_id = (request.headers.get('X-Request-ID') or '').strip()
        g.request_id = raw_req_id if _SAFE_REQUEST_ID_RE.match(raw_req_id) else uuid.uuid4().hex

        if not request.path.startswith('/api/'):
            return None
        if request.path.startswith('/api/health'):
            return None

        enforce_in_tests = os.getenv('ENABLE_RATE_LIMIT_IN_TESTS', '0') == '1'
        if app.config.get('TESTING') and not enforce_in_tests:
            return None

        limit = int(os.getenv('API_RATE_LIMIT_PER_MINUTE', '120'))
        if enforce_in_tests and os.getenv('TEST_RATE_LIMIT_MAX'):
            limit = int(os.getenv('TEST_RATE_LIMIT_MAX', '5'))

        bucket_key = f"{_client_identifier()}:{request.method}"
        allowed, remaining, retry_after = api_rate_limiter.check(bucket_key, limit_override=limit)
        g._rate_limit_remaining = remaining
        if not allowed:
            resp, code = api_error(
                "Rate limit exceeded. Please retry after the cooldown window.",
                status_code=429,
            )
            resp.headers['Retry-After'] = str(retry_after)
            resp.headers['X-RateLimit-Remaining'] = '0'
            return resp, code
        return None

    @app.after_request
    def _after_request_guard(response):
        req_id = getattr(g, 'request_id', None) or uuid.uuid4().hex
        response.headers.setdefault('X-Request-ID', req_id)

        started = getattr(g, '_request_started_at', None)
        if started is not None:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            response.headers.setdefault('X-Response-Time-Ms', str(elapsed_ms))

        if hasattr(g, '_rate_limit_remaining'):
            response.headers.setdefault('X-RateLimit-Remaining', str(g._rate_limit_remaining))

        response.headers.setdefault(
            'Content-Security-Policy',
            "default-src 'self' https://cdn.jsdelivr.net https://fonts.googleapis.com https://fonts.gstatic.com; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: blob:; "
            "frame-ancestors 'none';",
        )
        if request.path.startswith('/api/'):
            response.headers.setdefault('Cache-Control', 'no-store, max-age=0')
        return response
