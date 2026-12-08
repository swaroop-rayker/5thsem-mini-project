"""Small in-memory sliding-window rate limiter for the authentication endpoints.

Single-process only (the app runs one Uvicorn worker); counters reset on restart.
Two kinds of keys are used:
  * per client IP, taken from the left-most X-Forwarded-For entry when the request came
    through a reverse proxy (Caddy / Tailscale Funnel), otherwise the socket address;
  * per account email, so brute force against one account is capped even if the
    attacker rotates IP addresses or spoofs X-Forwarded-For.
"""

import math
import time
from collections import deque

from fastapi import Request

from app.core.exceptions import AppError


class RateLimitError(AppError):
    """Raised when a client exceeds an authentication rate limit."""

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            message=(
                "Too many attempts. Please wait "
                f"{max(1, math.ceil(retry_after_seconds / 60))} minute(s) and try again."
            ),
            code="RATE_LIMITED",
            status_code=429,
            details={"retry_after_seconds": retry_after_seconds},
        )


class SlidingWindowLimiter:
    """Counts events per key inside a rolling time window."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}

    def _window(self, key: str, window_seconds: int, now: float) -> deque[float]:
        events = self._events.setdefault(key, deque())
        while events and events[0] <= now - window_seconds:
            events.popleft()
        return events

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        """Raises RateLimitError if the key already has `limit` events in the window."""
        now = time.monotonic()
        events = self._window(key, window_seconds, now)
        if len(events) >= limit:
            raise RateLimitError(retry_after_seconds=int(events[0] + window_seconds - now) + 1)

    def hit(self, key: str, limit: int, window_seconds: int) -> None:
        """Checks the limit, then records one event for the key."""
        self.check(key, limit, window_seconds)
        self._events[key].append(time.monotonic())

    def record(self, key: str, window_seconds: int) -> None:
        """Records one event without checking (e.g. a failed login)."""
        self._window(key, window_seconds, time.monotonic()).append(time.monotonic())

    def clear(self, key: str) -> None:
        self._events.pop(key, None)

    def reset(self) -> None:
        self._events.clear()


auth_limiter = SlidingWindowLimiter()

# Limits (count, window in seconds)
LOGIN_PER_IP = (20, 5 * 60)
LOGIN_FAILURES_PER_EMAIL = (5, 15 * 60)
REGISTER_PER_IP = (10, 60 * 60)
FORGOT_PER_IP = (5, 15 * 60)
FORGOT_PER_EMAIL = (3, 15 * 60)


def client_ip(request: Request) -> str:
    """Best-effort client IP behind Caddy / Tailscale Funnel."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"
