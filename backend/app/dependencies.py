"""
FastAPI dependencies for API key authentication and rate limiting.
Injected into route handlers via Depends().
"""

import logging
import time
from collections import defaultdict
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# API Key Authentication
# ---------------------------------------------------------------------------

async def verify_api_key(
    x_api_key: Annotated[str | None, Header()] = None,
    settings: Settings = Depends(get_settings),
) -> str:
    """
    Validates the X-API-Key header against the configured secret.
    Returns the validated key on success for downstream traceability.
    """
    if x_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header. Authentication is required.",
        )

    if x_api_key != settings.api_key:
        logger.warning("Invalid API key attempt detected.")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key. Access denied.",
        )

    return x_api_key


# ---------------------------------------------------------------------------
# Rate Limiting (Sliding Window Counter)
# ---------------------------------------------------------------------------

class RateLimiter:
    """
    In-memory sliding-window rate limiter keyed by client IP.
    Tracks request timestamps and enforces a configurable
    requests-per-window limit.
    """

    def __init__(self) -> None:
        self._requests: dict[str, list[float]] = defaultdict(list)

    def _cleanup(self, client_id: str, window_start: float) -> None:
        """Removes timestamps outside the current sliding window."""
        self._requests[client_id] = [
            ts for ts in self._requests[client_id] if ts > window_start
        ]

    def check(self, client_id: str, max_requests: int, window_seconds: int) -> None:
        """
        Checks if the client has exceeded the rate limit.
        Raises HTTP 429 if the limit is surpassed.
        """
        now = time.monotonic()
        window_start = now - window_seconds

        self._cleanup(client_id, window_start)

        if len(self._requests[client_id]) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Rate limit exceeded. "
                    f"Maximum {max_requests} requests per {window_seconds} seconds."
                ),
            )

        self._requests[client_id].append(now)


# Singleton instance
_rate_limiter = RateLimiter()


async def enforce_rate_limit(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> None:
    """
    FastAPI dependency that enforces per-IP rate limiting.
    Extracts the client IP from the request and delegates to the RateLimiter.
    """
    client_ip = request.client.host if request.client else "unknown"
    _rate_limiter.check(
        client_id=client_ip,
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )
