"""
Unit tests for API key authentication and rate limiting dependencies.
"""

import pytest
from fastapi import HTTPException

from app.dependencies import RateLimiter, verify_api_key


class TestVerifyApiKey:
    """Tests for the API key verification dependency."""

    @pytest.mark.asyncio
    async def test_missing_api_key_raises_401(self):
        with pytest.raises(HTTPException) as exc_info:
            await verify_api_key(x_api_key=None)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_invalid_api_key_raises_403(self):
        """Uses a mock settings object to test key comparison."""

        class MockSettings:
            api_key = "correct-key"

        with pytest.raises(HTTPException) as exc_info:
            await verify_api_key(x_api_key="wrong-key", settings=MockSettings())
        assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_valid_api_key_returns_key(self):
        class MockSettings:
            api_key = "correct-key"

        result = await verify_api_key(x_api_key="correct-key", settings=MockSettings())
        assert result == "correct-key"


class TestRateLimiter:
    """Tests for the sliding window rate limiter."""

    def test_allows_requests_within_limit(self):
        limiter = RateLimiter()
        # Should not raise for requests within the limit
        for _ in range(5):
            limiter.check("client-1", max_requests=5, window_seconds=60)

    def test_blocks_requests_exceeding_limit(self):
        limiter = RateLimiter()
        for _ in range(3):
            limiter.check("client-2", max_requests=3, window_seconds=60)

        with pytest.raises(HTTPException) as exc_info:
            limiter.check("client-2", max_requests=3, window_seconds=60)
        assert exc_info.value.status_code == 429

    def test_different_clients_have_independent_limits(self):
        limiter = RateLimiter()
        for _ in range(3):
            limiter.check("client-a", max_requests=3, window_seconds=60)

        # client-b should still be allowed
        limiter.check("client-b", max_requests=3, window_seconds=60)
